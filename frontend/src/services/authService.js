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


export async function registerUser(payload) {
  const response = await apiFetch("/api/auth/register", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      ...payload,
      email: payload.email.trim().toLowerCase(),
    }),
  });

  return parseJsonResponse(response, "Registration failed");
}


export async function loginUser(payload) {
  const response = await apiFetch("/api/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      ...payload,
      email: payload.email.trim().toLowerCase(),
    }),
  });

  return parseJsonResponse(response, "Login failed");
}


export async function getUserProfile(userId) {
  const response = await apiFetch("/api/auth/profile", {
    headers: {
      "X-User-Id": userId,
    },
  });

  return parseJsonResponse(response, "Unable to load user profile");
}
