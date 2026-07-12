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

export async function getJournalTrades(userId) {
  if (!userId) {
    throw new Error("User ID is required to load journal trades.");
  }

  const response = await apiFetch("/api/journal", {
    headers: {
      "X-User-Id": String(userId),
    },
  });

  return parseJsonResponse(response, "Failed to load journal trades");
}

