import { apiFetch } from "./apiClient";

function extractErrorMessage(data, fallback = "Journal request failed") {
  if (!data) return fallback;

  if (Array.isArray(data.detail)) {
    const message = data.detail
      .map((item) => item?.msg || item?.message || String(item))
      .filter(Boolean)
      .join(" ");
    return message || fallback;
  }

  if (typeof data.detail === "string") return data.detail;
  if (typeof data.detail === "object" && data.detail !== null) {
    if (typeof data.detail.violationReason === "string" && data.detail.violationReason.trim()) {
      return data.detail.violationReason;
    }
    if (typeof data.detail.message === "string" && data.detail.message.trim()) {
      return data.detail.message;
    }
    if (typeof data.detail.validationReason === "string" && data.detail.validationReason.trim()) {
      return data.detail.validationReason;
    }
  }
  if (typeof data.message === "string") return data.message;
  if (typeof data.error === "string") return data.error;

  return fallback;
}

async function normalizeApiResult(result, fallbackError = "Journal request failed") {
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

export async function getJournalTrades(userId) {
  if (!userId) {
    throw new Error("User ID is required to load journal trades.");
  }

  const result = await apiFetch("/api/journal", {
    headers: {
      "X-User-Id": String(userId),
    },
  });

  return normalizeApiResult(result, "Failed to load journal trades");
}

export async function getTradingState(userId, currentPrice) {
  if (!userId) {
    throw new Error("User ID is required to load trading state.");
  }

  const params = new URLSearchParams();
  if (Number.isFinite(Number(currentPrice)) && Number(currentPrice) > 0) {
    params.set("current_price", String(Number(currentPrice)));
  }

  const path = params.toString() ? `/api/trading/state?${params.toString()}` : "/api/trading/state";
  const result = await apiFetch(path, {
    headers: {
      "X-User-Id": String(userId),
    },
  });

  return normalizeApiResult(result, "Failed to load trading state");
}

export async function openBackendTrade(userId, order) {
  if (!userId) {
    throw new Error("User ID is required to place a trade.");
  }

  const side = String(order?.side || "buy").toLowerCase();
  const endpoint = side === "sell" ? "/api/trading/sell" : "/api/trading/buy";
  const result = await apiFetch(endpoint, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": String(userId),
    },
    body: JSON.stringify({
      symbol: order.symbol || "BTCUSDT",
      price: Number(order.price),
      quantity: Number(order.quantity),
      leverage: Number(order.leverage),
      takeProfit: order.takeProfit ?? null,
      stopLoss: order.stopLoss ?? null,
      accountBalance: order.accountBalance ?? null,
    }),
  });

  return normalizeApiResult(result, "Failed to place trade");
}

export async function closeBackendTrade(userId, payload = {}) {
  if (!userId) {
    throw new Error("User ID is required to close a trade.");
  }
  if (!payload?.tradeId) {
    throw new Error("Trade ID is required to close a trade.");
  }

  const result = await apiFetch("/api/trading/exit", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": String(userId),
    },
    body: JSON.stringify({
      tradeId: String(payload.tradeId),
      price: payload.price ?? null,
      exitReason: payload.reason || payload.exitReason || "Manual Exit",
    }),
  });

  return normalizeApiResult(result, "Failed to close trade");
}

export async function updateBackendTradeProtection(userId, payload = {}) {
  if (!userId) {
    throw new Error("User ID is required to update trade protection.");
  }

  const result = await apiFetch("/api/trading/protection", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": String(userId),
    },
    body: JSON.stringify({
      tradeId: String(payload.tradeId),
      takeProfit: payload.takeProfit ?? null,
      stopLoss: payload.stopLoss ?? null,
      currentPrice: payload.currentPrice ?? null,
    }),
  });

  return normalizeApiResult(result, "Failed to update trade protection");
}
