import { apiFetch } from "./apiClient";

function extractValidationError(data, fallbackError = "Risk management request failed") {
  if (!data) return fallbackError;

  if (Array.isArray(data.detail)) {
    const message = data.detail
      .map((item) => item?.msg || item?.message || String(item))
      .filter(Boolean)
      .join(" ");
    return message || fallbackError;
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

  return fallbackError;
}

async function normalizeApiResult(result, fallbackError = "Risk management request failed") {
  if (result && typeof result.json === "function") {
    const data = await result.json().catch(() => null);

    if (!result.ok) {
      const detail = data?.detail || data?.message || data?.error;
      if (typeof detail === "string") {
        throw new Error(detail);
      }

      if (typeof data === "object" && data !== null) {
        throw new Error(extractValidationError(data, fallbackError));
      }

      throw new Error(fallbackError);
    }

    return normalizeRiskManagementResponse(data);
  }

  return normalizeRiskManagementResponse(result);
}

function normalizeRiskManagementResponse(data) {
  if (!data || typeof data !== "object") {
    return data;
  }

  const normalized = { ...data };

  if (!normalized.tradingPermissions && normalized.permissions) {
    normalized.tradingPermissions = normalized.permissions;
  }

  if (!normalized.tradingRestrictions && normalized.restrictions) {
    normalized.tradingRestrictions = normalized.restrictions;
  }

  if (normalized.cooldown?.remainingSeconds != null) {
    normalized.remainingTime = Number(normalized.cooldown.remainingSeconds);
    normalized.cooldownRemaining = Number(normalized.cooldown.remainingSeconds);
  } else if (normalized.remainingTime == null && normalized.cooldownRemaining != null) {
    normalized.remainingTime = normalized.cooldownRemaining;
  }

  const backendRemaining = Number(normalized.cooldown?.remainingSeconds ?? normalized.remainingTime ?? normalized.cooldownRemaining ?? 0);

  if (normalized.cooldown?.cooldownUntil != null || backendRemaining > 0) {
    normalized.cooldown = {
      ...normalized.cooldown,
      cooldownUntil: normalized.cooldown?.cooldownUntil,
      remainingSeconds: backendRemaining,
      cooldownStatus: backendRemaining > 0,
    };
  }

  if (backendRemaining > 0) {
    normalized.remainingTime = backendRemaining;
    normalized.cooldownRemaining = backendRemaining;
  }

  if (normalized.currentEma == null && normalized.ema != null) {
    normalized.currentEma = normalized.ema;
  }

  if (normalized.emaScore == null && normalized.ema != null) {
    normalized.emaScore = normalized.ema;
  }

  if (!normalized.traderLevel && normalized.level) {
    normalized.traderLevel = normalized.level;
  }

  if (!normalized.level && normalized.traderLevel) {
    normalized.level = normalized.traderLevel;
  }

  if (!normalized.tradingStatus && normalized.tradingAvailability?.status) {
    normalized.tradingStatus = normalized.tradingAvailability.status;
  }

  if (!normalized.tradingAvailability && (normalized.tradingStatus || normalized.remainingTime != null || normalized.cooldownStatus != null || normalized.cooldown?.remainingSeconds != null)) {
    const backendRemaining = Number(normalized.cooldown?.remainingSeconds ?? normalized.remainingTime ?? normalized.cooldownRemaining ?? 0);
    normalized.tradingAvailability = {
      status: normalized.tradingStatus || (backendRemaining > 0 ? "cooldown" : "ready"),
      remainingSeconds: backendRemaining,
      cooldownActive: backendRemaining > 0,
      canTrade: normalized.allowed ?? true,
      message: normalized.message || "Trading is available.",
    };
  }

  return normalized;
}

function toNonNegativeNumber(value) {
  const number = Number(value);
  return Number.isFinite(number) ? Math.max(0, number) : 0;
}

function toPositiveNumber(value, fieldName) {
  const number = Number(value);

  if (!Number.isFinite(number) || number <= 0) {
    throw new Error(`${fieldName} must be greater than zero.`);
  }

  return number;
}

function toOptionalNumber(value) {
  if (value === null || value === undefined || value === "" || value === "-") {
    return null;
  }

  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

export async function getRiskManagementStatus(userId, accountBalance) {
  if (!userId) {
    throw new Error("User ID is required to load risk management status.");
  }

  const params = new URLSearchParams({
    account_balance: String(toNonNegativeNumber(accountBalance)),
  });

  const result = await apiFetch(`/api/risk-management/status?${params.toString()}`, {
    headers: {
      "X-User-Id": String(userId),
    },
  });

  return normalizeApiResult(result, "Failed to load risk management status");
}

export async function validateRiskOrder(userId, payload = {}) {
  if (!userId) {
    throw new Error("User ID is required to validate risk.");
  }

  const requestBody = {
    ...payload,
    accountBalance: toPositiveNumber(payload.accountBalance, "Account balance"),
    tradeValue: toPositiveNumber(payload.tradeValue, "Trade value"),
    leverage: toPositiveNumber(payload.leverage, "Leverage"),
    takeProfit: toOptionalNumber(payload.takeProfit),
    stopLoss: toOptionalNumber(payload.stopLoss),
    price: toOptionalNumber(payload.price),
    quantity: toOptionalNumber(payload.quantity),
    side: payload.side ? String(payload.side).toLowerCase() : null,
    hasOpenPosition:
      typeof payload.hasOpenPosition === "boolean" ? payload.hasOpenPosition : null,
    currentOpenPosition: payload.currentOpenPosition || null,
  };

  const result = await apiFetch("/api/risk-management/validate-order", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": String(userId),
    },
    body: JSON.stringify(requestBody),
  });

  return normalizeApiResult(result, "Risk management validation failed");
}