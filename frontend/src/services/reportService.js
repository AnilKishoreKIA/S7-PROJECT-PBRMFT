import { apiFetch } from "./apiClient";

function extractErrorMessage(data, fallback = "Report request failed") {
  if (!data) return fallback;

  if (Array.isArray(data.detail)) {
    const message = data.detail
      .map((item) => item?.msg || item?.message || String(item))
      .filter(Boolean)
      .join(" ");
    return message || fallback;
  }

  if (typeof data.detail === "string") return data.detail;
  if (typeof data.message === "string") return data.message;
  if (typeof data.error === "string") return data.error;

  return fallback;
}

async function normalizeApiResult(result, fallbackError = "Report request failed") {
  if (result && typeof result.json === "function") {
    const data = await result.json().catch(() => null);

    if (!result.ok) {
      throw new Error(extractErrorMessage(data, fallbackError));
    }

    return data;
  }

  return result;
}

export async function getReport() {
  const result = await apiFetch("/report");
  return normalizeApiResult(result, "Failed to load report");
}
