import { apiFetch } from "./apiClient";

async function parseJsonResponse(response, fallbackMessage) {
  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const validationMessage = Array.isArray(data?.detail)
      ? data.detail.map((error) => error.msg).filter(Boolean).join(" ")
      : null;

    throw new Error(data?.message || validationMessage || data?.detail || fallbackMessage);
  }

  return data;
}

export async function getAccountSummary(userId, { currentPrice } = {}) {
  if (!userId) {
    throw new Error("User ID is required to load account summary.");
  }

  const params = new URLSearchParams();
  if (Number.isFinite(Number(currentPrice)) && Number(currentPrice) > 0) {
    params.set("current_price", String(Number(currentPrice)));
  }

  const path = params.toString() ? `/api/account/summary?${params.toString()}` : "/api/account/summary";

  const response = await apiFetch(path, {
    method: "GET",
    headers: {
      "X-User-Id": String(userId),
    },
  });

  return parseJsonResponse(response, "Unable to load account summary");
}

