import { apiFetch } from "./apiClient";

function extractErrorMessage(data, fallback = "Psychology request failed") {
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

async function normalizeApiResult(result, fallbackError = "Psychology request failed") {
  // Handles normal fetch Response
  if (result && typeof result.json === "function") {
    const data = await result.json().catch(() => null);

    if (!result.ok) {
      throw new Error(extractErrorMessage(data, fallbackError));
    }

    return data;
  }

  // Handles apiFetch implementations that already return parsed JSON
  return result;
}

export async function predictPsychology(trades = []) {
  if (!Array.isArray(trades)) {
    throw new Error("Psychology prediction requires a trades array.");
  }

  const result = await apiFetch("/api/psychology/predict", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ trades }),
  });

  return normalizeApiResult(result, "Psychology prediction failed");
}

export async function getLatestPsychology(userId) {
  if (!userId) {
    throw new Error("User ID is required to load latest psychology.");
  }

  const result = await apiFetch("/api/psychology/latest", {
    headers: {
      "X-User-Id": String(userId),
    },
  });

  return normalizeApiResult(result, "Failed to load latest psychology");
}