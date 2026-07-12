import { useEffect, useRef, useState } from "react";
import {
  SUPPORTED_LEVERAGE,
  buildOrderPreview,
  toOptionalNumber,
} from "../utils/tradingCalculations";
import { autoProtection, riskRewardRatio } from "../utils/riskUtils";

const STYLES = `
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

  * { box-sizing: border-box; margin: 0; padding: 0; }

  .op-root {
    width: 100%;
    max-width: 420px;
    overflow-y: auto;
    background: #131722;
    color: #d1d4dc;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    border-radius: 0;
    font-size: 13px;
  }

  .op-title {
    background: #1e2530;
    border: 1px solid #2a2e39;
    border-radius: 4px;
    padding: 11px 16px;
    text-align: center;
    font-size: 13px;
    font-weight: 600;
    color: #d1d4dc;
    letter-spacing: 0.3px;
    text-transform: uppercase;
  }

  .op-position-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #1e2530;
    border: 1px solid #2a2e39;
    border-radius: 4px;
    padding: 9px 12px;
    font-size: 12px;
    color: #787b86;
  }

  .op-position-banner.buy  { border-left: 2px solid #2962ff; }
  .op-position-banner.sell { border-left: 2px solid #f23645; }

  .op-position-side { font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }
  .op-position-side.buy  { color: #2962ff; }
  .op-position-side.sell { color: #f23645; }

  .op-position-pnl { font-weight: 600; font-size: 12px; }
  .op-position-pnl.pos { color: #26a69a; }
  .op-position-pnl.neg { color: #ef5350; }
  .op-position-pnl.loading { color: #787b86; }

  .op-bs-row {
    display: flex;
    border-radius: 4px;
    border: 1px solid #2a2e39;
    overflow: hidden;
    position: relative;
  }

  .op-sell-side, .op-buy-side {
    flex: 1;
    min-height: 72px;
    padding: 12px 14px;
    border: none;
    cursor: pointer;
    font-family: inherit;
    transition: background 0.12s, filter 0.12s;
  }

  .op-sell-side {
    background: #1a1f2e;
    text-align: left;
    border-right: 1px solid #2a2e39;
  }
  .op-sell-side:hover { background: #1f2535; filter: brightness(1.06); }

  .op-buy-side {
    background: #1a1f2e;
    text-align: right;
  }
  .op-buy-side:hover { background: #1a2235; filter: brightness(1.06); }

  .op-sell-side:active, .op-buy-side:active { filter: brightness(0.92); }

  .op-sell-side.selected {
    background: rgba(242, 54, 69, 0.08);
    box-shadow: inset 0 0 0 1.5px #f23645;
  }
  .op-buy-side.selected {
    background: rgba(41, 98, 255, 0.08);
    box-shadow: inset 0 0 0 1.5px #2962ff;
  }

  .op-bs-label {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    margin-bottom: 6px;
  }
  .op-sell-side .op-bs-label { color: #f23645; }
  .op-buy-side  .op-bs-label { color: #2962ff; }

  .op-bs-price {
    font-size: 20px;
    font-weight: 700;
    letter-spacing: -0.5px;
    line-height: 1.1;
    font-variant-numeric: tabular-nums;
  }
  .op-sell-side .op-bs-price { color: #f23645; }
  .op-buy-side  .op-bs-price { color: #2962ff; }

  .op-center-badge {
    position: absolute;
    left: 50%;
    top: 50%;
    transform: translate(-50%, -50%);
    background: #1e2530;
    border: 1px solid #2a2e39;
    padding: 4px 10px;
    border-radius: 3px;
    font-size: 11px;
    font-weight: 600;
    color: #787b86;
    white-space: nowrap;
    z-index: 2;
    pointer-events: none;
    font-variant-numeric: tabular-nums;
  }

  .op-market-row   { display: flex; flex-direction: column; gap: 8px; align-items: center; }
  .op-market-label { font-size: 11px; font-weight: 600; color: #787b86; text-transform: uppercase; letter-spacing: 0.6px; }
  .op-divider      { width: 100%; height: 1px; background: #2a2e39; }

  .op-section-label {
    font-size: 11px;
    font-weight: 600;
    color: #787b86;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    margin-bottom: 7px;
  }

  .op-qty-toggle {
    display: flex;
    background: #1e2530;
    border: 1px solid #2a2e39;
    border-radius: 4px;
    overflow: hidden;
    padding: 3px;
    gap: 3px;
  }
  .op-qty-toggle button {
    flex: 1;
    border: none;
    background: transparent;
    color: #787b86;
    padding: 8px 0;
    font-size: 12px;
    font-weight: 500;
    border-radius: 3px;
    cursor: pointer;
    transition: background 0.12s, color 0.12s;
    font-family: inherit;
    letter-spacing: 0.2px;
  }
  .op-qty-toggle button.active {
    background: #2962ff;
    color: #ffffff;
    font-weight: 600;
  }
  .op-qty-toggle button:hover:not(.active) { background: #2a2e39; color: #d1d4dc; }

  .op-qty-box {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border: 1px solid #2a2e39;
    border-radius: 4px;
    padding: 0 12px;
    height: 40px;
    background: #1e2530;
    transition: border-color 0.12s, box-shadow 0.12s;
  }
  .op-qty-box:focus-within {
    border-color: #2962ff;
    box-shadow: 0 0 0 2px rgba(41, 98, 255, 0.15);
  }
  .op-qty-input {
    font-size: 14px;
    font-weight: 600;
    color: #d1d4dc;
    background: transparent;
    border: none;
    outline: none;
    width: 100%;
    font-family: inherit;
    font-variant-numeric: tabular-nums;
  }
  .op-qty-input::placeholder { color: #4a4e5a; }
  .op-qty-input::-webkit-outer-spin-button,
  .op-qty-input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }

  .op-qty-right {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 12px;
    color: #787b86;
    font-weight: 500;
    white-space: nowrap;
    padding-left: 8px;
    border-left: 1px solid #2a2e39;
    margin-left: 6px;
  }

  .op-leverage-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 5px; }
  .op-leverage-grid button {
    height: 36px;
    background: #1e2530;
    border: 1px solid #2a2e39;
    color: #787b86;
    border-radius: 4px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: border-color 0.12s, color 0.12s, background 0.12s;
    font-family: inherit;
    letter-spacing: 0.2px;
  }
  .op-leverage-grid button.active {
    border-color: #2962ff;
    color: #2962ff;
    background: rgba(41, 98, 255, 0.1);
  }
  .op-leverage-grid button:hover:not(.active) {
    border-color: #434651;
    color: #d1d4dc;
    background: #252a36;
  }
  .op-leverage-grid button:disabled { opacity: 0.35; cursor: not-allowed; }

  .op-risk-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .op-risk-toggle {
    height: 36px;
    border-radius: 4px;
    border: 1px solid #2a2e39;
    background: #1e2530;
    color: #787b86;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    font-family: inherit;
    letter-spacing: 0.3px;
    transition: border-color 0.12s, color 0.12s, background 0.12s;
  }
  .op-risk-toggle:hover:not(.active) { border-color: #434651; color: #d1d4dc; }
  .op-risk-toggle.tp.active { border-color: #26a69a; color: #26a69a; background: rgba(38, 166, 154, 0.08); }
  .op-risk-toggle.sl.active { border-color: #ef5350; color: #ef5350; background: rgba(239, 83, 80, 0.08); }
  .op-risk-toggle:disabled { opacity: 0.45; cursor: not-allowed; }

  .op-risk-mode-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
    margin-top: 6px;
  }
  .op-risk-mode {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    color: #787b86;
    font-size: 10px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.35px;
  }
  .op-risk-badge {
    display: inline-flex;
    align-items: center;
    min-height: 18px;
    padding: 0 6px;
    border-radius: 999px;
    background: rgba(41, 98, 255, 0.12);
    border: 1px solid rgba(41, 98, 255, 0.28);
    color: #7aa2ff;
    font-size: 9px;
    font-weight: 900;
    white-space: nowrap;
  }
  .op-risk-badge.manual {
    background: rgba(120, 123, 134, 0.12);
    border-color: rgba(120, 123, 134, 0.25);
    color: #9aa4b2;
  }
  .op-risk-reward {
    margin-top: 7px;
    display: flex;
    justify-content: space-between;
    gap: 12px;
    color: #787b86;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.35px;
  }
  .op-risk-reward strong {
    color: #d1d4dc;
    font-variant-numeric: tabular-nums;
  }
  .op-risk-reward-note {
    color: #8f9bb3;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.05em;
  }

  .op-risk-inputs { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 7px; }
  .op-risk-input {
    min-width: 0;
    border: 1px solid #2a2e39;
    border-radius: 4px;
    background: #1e2530;
    color: #d1d4dc;
    height: 36px;
    padding: 0 10px;
    font-family: inherit;
    font-size: 12px;
    font-weight: 500;
    outline: none;
    transition: border-color 0.12s, box-shadow 0.12s;
    font-variant-numeric: tabular-nums;
  }
  .op-risk-input::placeholder { color: #4a4e5a; }
  .op-risk-input:focus { border-color: #2962ff; box-shadow: 0 0 0 2px rgba(41, 98, 255, 0.12); }
  .op-risk-input:disabled { opacity: 0.35; cursor: not-allowed; }

  .op-risk-save {
    width: 100%;
    height: 38px;
    margin-top: 8px;
    border-radius: 4px;
    border: 1px solid #2a2e39;
    background: #1e2530;
    color: #d1d4dc;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    font-family: inherit;
    letter-spacing: 0.3px;
    transition: background 0.12s, border-color 0.12s, color 0.12s;
  }
  .op-risk-save:hover {
    background: #252a36;
    border-color: #434651;
    color: #ffffff;
  }
  .op-risk-save:disabled {
    opacity: 0.35;
    cursor: not-allowed;
  }

  .op-info-panel {
    background: #1e2530;
    border: 1px solid #2a2e39;
    border-radius: 4px;
    padding: 11px 12px 10px;
  }
  .op-info-title {
    color: #787b86;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    padding-bottom: 10px;
    border-bottom: 1px solid #2a2e39;
    margin-bottom: 10px;
  }
  .op-info-block { display: flex; flex-direction: column; gap: 8px; }
  .op-info-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    font-size: 12px;
    line-height: 1.2;
  }
  .op-info-key {
    display: flex;
    align-items: center;
    gap: 4px;
    color: #787b86;
    font-weight: 500;
  }
  .op-info-help {
    width: 13px;
    height: 13px;
    border-radius: 50%;
    background: #2a2e39;
    color: #787b86;
    font-size: 9px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
    transition: background 0.12s, color 0.12s;
  }
  .op-info-help:hover { background: #434651; color: #d1d4dc; }

  .op-info-val {
    color: #d1d4dc;
    font-weight: 600;
    text-align: right;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }
  .op-info-val.strong { color: #ffffff; }
  .op-info-val.pos    { color: #26a69a; }
  .op-info-val.neg    { color: #ef5350; }
  .op-risk-coach {
    background: #101620;
    border: 1px solid #2a2e39;
    border-radius: 6px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 11px;
  }
  .op-risk-coach-head {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    align-items: center;
    color: #d1d4dc;
    font-size: 13px;
    font-weight: 700;
  }
  .op-risk-level {
    color: #facc15;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    padding: 3px 7px;
    border-radius: 999px;
    background: rgba(250, 204, 21, 0.1);
    border: 1px solid rgba(250, 204, 21, 0.25);
  }
  .op-risk-note {
    color: #9aa4b2;
    font-size: 11px;
    line-height: 1.35;
  }
  .op-risk-grid-mini {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }
  .op-risk-mini {
    background: #0b0f19;
    border: 1px solid #252c3a;
    border-radius: 6px;
    padding: 9px;
    color: #787b86;
    font-size: 10px;
    font-weight: 700;
    min-height: 58px;
    text-transform: uppercase;
    letter-spacing: 0.35px;
  }
  .op-risk-mini strong {
    display: block;
    margin-top: 6px;
    color: #d1d4dc;
    font-size: 15px;
    line-height: 1.1;
    letter-spacing: 0;
    text-transform: none;
    font-variant-numeric: tabular-nums;
  }
  .op-risk-mini.cooldown-active {
    border-color: rgba(242, 153, 74, 0.55);
    background: rgba(242, 153, 74, 0.08);
  }
  .op-risk-mini.cooldown-active strong { color: #f2994a; }
  .op-risk-mini.cooldown-ready {
    border-color: rgba(38, 166, 154, 0.45);
    background: rgba(38, 166, 154, 0.08);
  }
  .op-risk-mini.cooldown-ready strong { color: #26a69a; }
  .op-cooldown-state {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    margin-top: 5px;
    font-size: 10px;
    font-weight: 800;
  }
  .op-cooldown-state::before {
    content: "";
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: currentColor;
  }
  .op-risk-error { color: #ef5350; font-size: 11px; font-weight: 700; }

  .op-progress-track {
    height: 3px;
    background: #2a2e39;
    border-radius: 999px;
    overflow: hidden;
    margin-top: -3px;
  }
  .op-progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #2962ff, #5b9cf6);
    border-radius: 999px;
    transition: width 0.2s ease;
  }

  .op-place-btn {
    width: 100%;
    height: 44px;
    border: none;
    border-radius: 4px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    transition: filter 0.12s, transform 0.12s, box-shadow 0.12s;
    font-family: inherit;
    letter-spacing: 0.4px;
    color: #ffffff;
    text-transform: uppercase;
  }
  .op-place-btn.buy  { background: #2962ff; }
  .op-place-btn.sell { background: #f23645; }

  .op-place-btn:hover:not(:disabled)  { filter: brightness(1.12); transform: translateY(-1px); box-shadow: 0 6px 20px rgba(0,0,0,0.3); }
  .op-place-btn:active:not(:disabled) { filter: brightness(0.9); transform: translateY(0); }
  .op-place-btn:disabled { opacity: 0.3; cursor: not-allowed; }

  .op-exit-btn {
    width: 100%;
    height: 44px;
    background: transparent;
    color: #f23645;
    border: 1px solid #f23645;
    border-radius: 4px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: background 0.12s, transform 0.12s;
    font-family: inherit;
    letter-spacing: 0.4px;
    text-transform: uppercase;
  }
  .op-exit-btn:hover:not(:disabled) {
    background: rgba(242, 54, 69, 0.1);
    transform: translateY(-1px);
  }
  .op-exit-btn:disabled { opacity: 0.3; cursor: not-allowed; }

  .op-last-action {
    text-align: center;
    font-size: 11px;
    color: #4a4e5a;
    margin-top: -4px;
    letter-spacing: 0.2px;
  }
`;

function fmtUSD(n) {
  return Number(n || 0).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function limitDecimals(value, maxDecimals = 8) {
  const normalized = String(value || "").replace(/[^\d.]/g, "");
  const [whole, ...decimalParts] = normalized.split(".");
  const decimal = decimalParts.join("").slice(0, maxDecimals);
  return decimalParts.length > 0 ? `${whole}.${decimal}` : whole;
}

function formatBTC(value) {
  return Number(value || 0).toLocaleString(undefined, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 8,
  });
}

function formatOrderInfoUsd(value, decimals = 2) {
  return Number(value || 0).toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function formatCooldown(seconds) {
  const safeSeconds = Math.max(0, Math.floor(Number(seconds) || 0));
  const minutes = Math.floor(safeSeconds / 60);
  const remainingSeconds = safeSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(remainingSeconds).padStart(2, "0")}`;
}

function cooldownSeconds(cooldown) {
  if (!cooldown) return 0;
  if (cooldown.cooldownUntil) {
    const parsed = Date.parse(String(cooldown.cooldownUntil).replace(" ", "T"));
    if (Number.isFinite(parsed)) {
      return Math.max(0, Math.ceil((parsed - Date.now()) / 1000));
    }
  }
  return Math.max(0, Math.floor(Number(cooldown.remainingSeconds) || 0));
}

function numberInputFromValue(value) {
  const parsed = toOptionalNumber(value);
  return parsed === null ? "" : String(parsed);
}

function riskValue(enabled, value) {
  if (!enabled) return null;
  const parsed = toOptionalNumber(value);
  return parsed && parsed > 0 ? parsed : null;
}

// riskRewardRatio imported from ../utils/riskUtils as a canonical frontend utility

const LEVERAGE_OPTIONS = SUPPORTED_LEVERAGE;

export default function OrderPanel({
  btcPrice = 62000,
  availableBalance = 100000,
  openPosition = null,
  onBuy,
  onSell,
  onExit,
  onUpdateRisk,
  exitInProgress = false,
  marketPriceReady = true,
  riskStatus = null,
  riskLoading = false,
  riskError = "",
}) {
  const price = Number(btcPrice || 62000);
  const [side, setSide] = useState("buy");
  const [leverage, setLeverage] = useState(1);
  const [unitQuantity, setUnitQuantity] = useState(0);
  const [inputValue, setInputValue] = useState("");
  const [takeProfitEnabled, setTakeProfitEnabled] = useState(false);
  const [stopLossEnabled, setStopLossEnabled] = useState(false);
  const [takeProfit, setTakeProfit] = useState("");
  const [stopLoss, setStopLoss] = useState("");
  const [lastAction, setLastAction] = useState(null);
  const [cooldownRemaining, setCooldownRemaining] = useState(0);
  const lastAutoProtectionRef = useRef({ takeProfit: "", stopLoss: "" });

  const spread = 0.1;
  const bid = price;
  const ask = price + spread;
  const effectiveLeverage = leverage;
  const entryPrice = side === "buy" ? ask : bid;
  const orderQuantity = unitQuantity;
  const hasOpenPosition = !!openPosition;
  const permissions = riskStatus?.tradingPermissions || riskStatus?.permissions || {};
  const restrictions = riskStatus?.tradingRestrictions || riskStatus?.restrictions || {};
  const allowedLeverage = Array.isArray(permissions.allowedLeverage)
    ? permissions.allowedLeverage
    : Array.isArray(riskStatus?.rules?.allowedLeverage)
    ? riskStatus.rules.allowedLeverage
    : [];
  const takeProfitMode = riskStatus?.rules?.takeProfitMode ?? "unknown";
  const stopLossMode = riskStatus?.rules?.stopLossMode ?? "unknown";
  const takeProfitLocked = riskStatus?.rules?.takeProfitEditable === false;
  const stopLossLocked = riskStatus?.rules?.stopLossEditable === false;
  const takeProfitAuto = String(takeProfitMode).startsWith("auto");
  const stopLossAuto = String(stopLossMode).startsWith("auto");
  const backendAutoTakeProfit = Boolean(permissions.autoTakeProfit ?? false);
  const backendAutoStopLoss = Boolean(permissions.autoStopLoss ?? false);
  const backendCapitalAllocation = permissions.capitalAllocationPct ?? riskStatus?.capitalAllocationPct ?? riskStatus?.rules?.capitalAllocationPct ?? riskStatus?.capitalAllocation ?? null;
  const generatedProtection = autoProtection(side, entryPrice, riskStatus?.rules);
  const availability = riskStatus?.tradingAvailability || {};
  const backendRemainingTime = Number(riskStatus?.cooldown?.remainingSeconds ?? riskStatus?.remainingTime ?? riskStatus?.cooldownRemaining ?? availability.remainingSeconds ?? 0);
  const backendCooldownActive = backendRemainingTime > 0;
  const backendCooldownLabel = backendCooldownActive ? "Active" : "Ready";
  const cooldownActive = backendCooldownActive;
  const cooldownLabel = cooldownActive ? formatCooldown(backendRemainingTime) : "READY";
  const cooldownStateLabel = cooldownActive ? "Cooldown Active" : "Cooldown Ready";
  const canSubmitOrder = orderQuantity > 0 && !hasOpenPosition && (availability.canTrade !== false) && backendCooldownActive === false;
  // If there's an active open position, compute RR using the stored entry and protections
  // so the displayed Risk:Reward remains fixed after order entry and doesn't follow live price.
  const rrSide = hasOpenPosition ? String(openPosition?.side || side).toLowerCase() : side;
  const rrEntryPrice = hasOpenPosition ? (openPosition?.entryPrice ?? openPosition?.fill ?? entryPrice) : entryPrice;
  const rrTakeProfit = hasOpenPosition ? (openPosition?.takeProfit ?? takeProfit) : takeProfit;
  const rrStopLoss = hasOpenPosition ? (openPosition?.stopLoss ?? stopLoss) : stopLoss;
  const storedRiskRewardRatio = hasOpenPosition ? openPosition?.riskRewardRatio : null;
  const riskRewardRatioValue = storedRiskRewardRatio ?? riskRewardRatio(rrSide, rrEntryPrice, rrTakeProfit, rrStopLoss);
  const riskRewardLabel = riskRewardRatioValue == null ? "—" : `1:${Number(riskRewardRatioValue).toFixed(2)}`;
  const riskRewardNote = hasOpenPosition ? "Fixed at entry" : "";

  const orderPreview = buildOrderPreview({
    side,
    price: entryPrice,
    quantity: orderQuantity,
    leverage: effectiveLeverage,
  });

  const activeSnapshot = hasOpenPosition ? openPosition : orderPreview;
  const activeLeverage = activeSnapshot?.leverage || 1;
  const tradeValue = activeSnapshot?.tradeValue || 0;
  const activeMargin = activeSnapshot?.marginUsed || 0;
  const marginUsagePct =
    availableBalance + activeMargin > 0
      ? Math.min(100, Math.max(0, (activeMargin / (availableBalance + activeMargin)) * 100))
      : 0;

  const openPositionId = openPosition?.id;
  const openPositionTakeProfit = openPosition?.takeProfit;
  const openPositionStopLoss = openPosition?.stopLoss;
  const tickValue = activeSnapshot?.tickValue || 0;
  const normalizedOpenSide = String(openPosition?.side || "").toLowerCase();

  useEffect(() => {
    if (!hasOpenPosition) {
      return;
    }

    const nextTakeProfit = numberInputFromValue(openPositionTakeProfit);
    const nextStopLoss = numberInputFromValue(openPositionStopLoss);

    setTakeProfit(nextTakeProfit);
    setStopLoss(nextStopLoss);
    setTakeProfitEnabled(nextTakeProfit !== "");
    setStopLossEnabled(nextStopLoss !== "");
  }, [hasOpenPosition, openPositionId, openPositionTakeProfit, openPositionStopLoss]);

  useEffect(() => {
    if (hasOpenPosition) return;

    setTakeProfit("");
    setStopLoss("");
    setTakeProfitEnabled(false);
    setStopLossEnabled(false);
  }, [hasOpenPosition]);

  useEffect(() => {
    if (hasOpenPosition) return;

    const previousAuto = lastAutoProtectionRef.current;
    const nextAuto = {
      takeProfit: String(generatedProtection.takeProfit || ""),
      stopLoss: String(generatedProtection.stopLoss || ""),
    };

    if (takeProfitLocked) {
      setTakeProfit(nextAuto.takeProfit);
      setTakeProfitEnabled(true);
    } else if (
      takeProfitAuto
      && (!takeProfit || takeProfit === previousAuto.takeProfit)
    ) {
      setTakeProfit(nextAuto.takeProfit);
      setTakeProfitEnabled(true);
    }

    if (stopLossLocked) {
      setStopLoss(nextAuto.stopLoss);
      setStopLossEnabled(true);
    } else if (
      stopLossAuto
      && (!stopLoss || stopLoss === previousAuto.stopLoss)
    ) {
      setStopLoss(nextAuto.stopLoss);
      setStopLossEnabled(true);
    }

    lastAutoProtectionRef.current = nextAuto;
  }, [
    generatedProtection.stopLoss,
    generatedProtection.takeProfit,
    hasOpenPosition,
    stopLoss,
    stopLossAuto,
    stopLossEnabled,
    stopLossLocked,
    takeProfit,
    takeProfitAuto,
    takeProfitEnabled,
    takeProfitLocked,
  ]);

  useEffect(() => {
    setCooldownRemaining(cooldownSeconds(riskStatus?.cooldown));
  }, [riskStatus?.cooldown?.cooldownUntil, riskStatus?.cooldown?.remainingSeconds]);

  useEffect(() => {
    if (cooldownRemaining <= 0) return undefined;
    const timer = window.setInterval(() => {
      setCooldownRemaining((remaining) => Math.max(0, remaining - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldownRemaining]);

  function handleQtyChange(e) {
    const raw = limitDecimals(e.target.value);
    setInputValue(raw);

    const val = Number(raw);
    if (!Number.isFinite(val) || val < 0) {
      setUnitQuantity(0);
      return;
    }

    setUnitQuantity(val);
  }

  function handleLeverageChange(nextLeverage) {
    if (!Array.isArray(allowedLeverage) || !allowedLeverage.includes(nextLeverage)) return;
    setLeverage(nextLeverage);
  }

  function handleRiskPriceChange(setter) {
    return (e) => setter(limitDecimals(e.target.value, 3));
  }

  function buildOrder(orderSide) {
    const executionPrice = Number((orderSide === "buy" ? ask : bid).toFixed(2));
    const preview = buildOrderPreview({
      side: orderSide,
      price: executionPrice,
      quantity: orderQuantity,
      leverage: effectiveLeverage,
    });

    return {
      symbol: "BTCUSDT",
      side: orderSide,
      price: executionPrice,
      quantity: orderQuantity,
      leverage: effectiveLeverage,
      tradeValue: preview.tradeValue,
      margin: preview.marginUsed,
      takeProfit: takeProfitLocked
        ? generatedProtection.takeProfit
        : riskValue(takeProfitEnabled, takeProfit),
      stopLoss: stopLossLocked
        ? generatedProtection.stopLoss
        : riskValue(stopLossEnabled, stopLoss),
    };
  }

  async function handleBuyClick(order = buildOrder("buy")) {
    setLastAction("AI Risk Coach validating order...");
    try {
      const result = onBuy ? await onBuy(order) : null;
      setLastAction(result?.message || `Bought ${order.quantity} BTC @ ${order.price} (${order.leverage}x)`);
    } catch (error) {
      setLastAction(error.message || "Order validation failed");
    }
  }

  async function handleSellClick(order = buildOrder("sell")) {
    setLastAction("AI Risk Coach validating order...");
    try {
      const result = onSell ? await onSell(order) : null;
      setLastAction(result?.message || `Sold ${order.quantity} BTC @ ${order.price} (${order.leverage}x)`);
    } catch (error) {
      setLastAction(error.message || "Order validation failed");
    }
  }

  async function handleExitClick() {
    setLastAction("Closing position...");
    try {
      const result = onExit
        ? await onExit({ tradeId: openPosition?.id, price: Number(price.toFixed(2)) })
        : null;
      setLastAction(result?.message || "Position exit requested");
    } catch (error) {
      setLastAction(error.message || "Position exit failed");
    }
  }

  async function handlePlaceTradeClick() {
    const order = buildOrder(side);
    if (side === "buy") await handleBuyClick(order);
    else await handleSellClick(order);
  }

  async function handleSaveRiskClick() {
    setLastAction("Updating TP / SL...");
    try {
      const result = onUpdateRisk
        ? await onUpdateRisk({
            takeProfit: riskValue(takeProfitEnabled, takeProfit),
            stopLoss: riskValue(stopLossEnabled, stopLoss),
          })
        : null;

      setLastAction(result?.message || "Take profit / stop loss updated");
    } catch (error) {
      setLastAction(error.message || "Take profit / stop loss update failed");
    }
  }

  return (
    <>
      <style>{STYLES}</style>
      <div className="op-root">
        <div className="op-title">Order</div>

        <div className="op-risk-coach">
          <div className="op-risk-coach-head">
            <span>AI Risk Coach</span>
            <span className="op-risk-level">
              {riskLoading ? "Loading" : riskStatus?.level || "High Risk"}
            </span>
          </div>
          <div className="op-risk-grid-mini">
            <div className="op-risk-mini">
              Current Score
              <strong>{Math.round(Number(riskStatus?.overallScore ?? 0))}/100</strong>
            </div>
            <div className="op-risk-mini">
              Current EMA
              <strong>{Math.round(Number(riskStatus?.currentEma ?? riskStatus?.emaScore ?? 0))}/100</strong>
            </div>
            <div className="op-risk-mini">
              Max Trade Value
              <strong>{formatOrderInfoUsd(riskStatus?.limits?.maxTradeValue || 0)}</strong>
            </div>
            <div className="op-risk-mini">
              Max Allowed Loss
              <strong>{formatOrderInfoUsd(riskStatus?.limits?.maxLossPerTrade || 0)}</strong>
            </div>
            <div className="op-risk-mini">
              Allowed Leverage
              <strong>{Array.isArray(allowedLeverage) ? allowedLeverage.join(", ") + "x" : `${allowedLeverage}x`}</strong>
            </div>
            <div className="op-risk-mini">
              Recommended Leverage
              <strong>{permissions.recommendedLeverage ?? riskStatus?.rules?.recommendedLeverage ?? 10}x</strong>
            </div>
            <div className="op-risk-mini">
              Auto TP
              <strong>{backendAutoTakeProfit ? "Enabled" : "Disabled"}</strong>
            </div>
            <div className="op-risk-mini">
              Auto SL
              <strong>{backendAutoStopLoss ? "Enabled" : "Disabled"}</strong>
            </div>
            <div className="op-risk-mini">
              Capital Allocation
              <strong>{backendCapitalAllocation == null ? "—" : `${backendCapitalAllocation}%`}</strong>
            </div>
            <div className={`op-risk-mini ${backendCooldownActive ? "cooldown-active" : "cooldown-ready"}`}>
              Cooldown Status
              <strong>{backendCooldownLabel}</strong>
              <span className="op-cooldown-state">
                {backendRemainingTime > 0 ? formatCooldown(backendRemainingTime) : "No cooldown"}
              </span>
            </div>
          </div>
          <div className="op-risk-note">
            Level uses the latest 10-trade EMA of completed-trade psychology scores. Current score still updates after every completed trade.
          </div>
          <div className="op-risk-note" style={{ color: cooldownActive ? "#f2994a" : "#26a69a" }}>
            Trading availability: {cooldownActive ? (availability.reason || "Cooldown active") : (availability.message || "Trading is available")}
          </div>
          {riskError && <div className="op-risk-error">{riskError}</div>}
        </div>

        {hasOpenPosition && (
          <div className={`op-position-banner ${normalizedOpenSide}`}>
            <span>
              Open position:{" "}
              <span className={`op-position-side ${normalizedOpenSide}`}>
                {normalizedOpenSide}
              </span>{" "}
              {formatBTC(openPosition.quantity ?? openPosition.qty)} BTC @ {fmtUSD(openPosition.entryPrice ?? openPosition.fill)} ({openPosition.leverage}x)
            </span>
            <span className={`op-position-pnl ${marketPriceReady ? ((openPosition.unrealizedPnl || 0) >= 0 ? "pos" : "neg") : "loading"}`}>
              {marketPriceReady ? (
                <>
                  {(openPosition.unrealizedPnl || 0) >= 0 ? "+" : ""}
                  {fmtUSD(openPosition.unrealizedPnl || 0)}
                </>
              ) : (
                "PnL loading"
              )}
            </span>
          </div>
        )}

        {!hasOpenPosition && (
          <>
            <div className="op-bs-row">
              <button className={`op-sell-side ${side === "sell" ? "selected" : ""}`} onClick={() => setSide("sell")}>
                <div className="op-bs-label">Sell</div>
                <div className="op-bs-price">{bid.toFixed(1)}</div>
              </button>
              <div className="op-center-badge">{orderQuantity > 0 ? formatBTC(orderQuantity) : "--"}</div>
              <button className={`op-buy-side ${side === "buy" ? "selected" : ""}`} onClick={() => setSide("buy")}>
                <div className="op-bs-label">Buy</div>
                <div className="op-bs-price">{ask.toFixed(1)}</div>
              </button>
            </div>

            <div className="op-market-row">
              <div className="op-market-label">Market</div>
              <div className="op-divider" />
            </div>

            <div>
              <div className="op-section-label">Quantity</div>
            </div>

            <div className="op-qty-box">
              <input
                className="op-qty-input"
                type="number"
                min="0"
                step="0.00000001"
                placeholder="0.000"
                value={inputValue}
                onChange={handleQtyChange}
              />
              <span className="op-qty-right">BTC</span>
            </div>

            <div>
              <div className="op-section-label">Leverage</div>
              <div className="op-leverage-grid">
                {LEVERAGE_OPTIONS.map((lv) => (
                  <button
                    key={lv}
                    className={leverage === lv ? "active" : ""}
                    onClick={() => handleLeverageChange(lv)}
                    disabled={!Array.isArray(allowedLeverage) || !allowedLeverage.includes(lv)}
                  >
                    {lv}x
                  </button>
                ))}
              </div>
            </div>
          </>
        )}

        <div>
          <div className="op-section-label">Take profit / Stop loss</div>
          <div className="op-risk-grid">
            <button
              className={`op-risk-toggle tp ${takeProfitEnabled ? "active" : ""}`}
              onClick={() => {
                if (!takeProfitLocked) setTakeProfitEnabled((enabled) => !enabled);
              }}
              disabled={takeProfitLocked}
            >
              Take Profit
            </button>
            <button
              className={`op-risk-toggle sl ${stopLossEnabled ? "active" : ""}`}
              onClick={() => {
                if (!stopLossLocked) setStopLossEnabled((enabled) => !enabled);
              }}
              disabled={stopLossLocked}
            >
              Stop Loss
            </button>
          </div>
          <div className="op-risk-mode-row">
            <div className="op-risk-mode">
              TP
              <span className={`op-risk-badge ${takeProfitAuto ? "" : "manual"}`}>
                {takeProfitLocked ? "AUTO" : takeProfitAuto ? "AUTO (Editable)" : "Manual TP"}
              </span>
            </div>
            <div className="op-risk-mode">
              SL
              <span className={`op-risk-badge ${stopLossAuto ? "" : "manual"}`}>
                {stopLossLocked ? "AUTO" : stopLossAuto ? "AUTO (Editable)" : "Manual SL"}
              </span>
            </div>
          </div>
          <div className="op-risk-inputs">
            <input
              className="op-risk-input"
              type="number"
              min="0"
              step="0.001"
              placeholder="TP price"
              value={takeProfit}
              disabled={!takeProfitEnabled || takeProfitLocked}
              onChange={handleRiskPriceChange(setTakeProfit)}
            />
            <input
              className="op-risk-input"
              type="number"
              min="0"
              step="0.001"
              placeholder="SL price"
              value={stopLoss}
              disabled={!stopLossEnabled || stopLossLocked}
              onChange={handleRiskPriceChange(setStopLoss)}
            />
          </div>
          <div className="op-risk-reward">
            <span>Risk : Reward</span>
            <strong>{riskRewardLabel}</strong>
            {riskRewardNote && <span className="op-risk-reward-note">{riskRewardNote}</span>}
          </div>
          {hasOpenPosition && (
            <button className="op-risk-save" onClick={handleSaveRiskClick} disabled={takeProfitLocked && stopLossLocked}>
              Save TP / SL
            </button>
          )}
        </div>

        <div className="op-info-panel">
          <div className="op-info-title">Order info</div>
          <div className="op-info-block">
            <div className="op-info-row">
              <span className="op-info-key">
                Margin<span className="op-info-help">?</span>
              </span>
              <span className="op-info-val">
                {formatOrderInfoUsd(activeMargin)} / {formatOrderInfoUsd(availableBalance)}
              </span>
            </div>
            <div className="op-progress-track">
              <div className="op-progress-fill" style={{ width: `${marginUsagePct}%` }} />
            </div>
            <div className="op-info-row">
              <span className="op-info-key">Leverage</span>
              <span className="op-info-val">{activeLeverage}x</span>
            </div>
            <div className="op-info-row">
              <span className="op-info-key">Tick value</span>
              <span className="op-info-val">{formatOrderInfoUsd(tickValue, 4)} USD</span>
            </div>
            <div className="op-info-row">
              <span className="op-info-key">Trade value</span>
              <span className="op-info-val">{formatOrderInfoUsd(tradeValue)} USD</span>
            </div>
          </div>
        </div>

        {!hasOpenPosition ? (
          <button
            className={`op-place-btn ${side}`}
            onClick={handlePlaceTradeClick}
            disabled={!canSubmitOrder}
          >
            Place Trade — {side === "buy" ? "Buy" : "Sell"} {formatBTC(orderQuantity)} BTC
          </button>
        ) : (
          <button className="op-exit-btn" onClick={handleExitClick} disabled={exitInProgress}>
            {exitInProgress ? "Closing position..." : "Manual Exit"}
          </button>
        )}

        {lastAction && <div className="op-last-action">{lastAction}</div>}
      </div>
    </>
  );
}
