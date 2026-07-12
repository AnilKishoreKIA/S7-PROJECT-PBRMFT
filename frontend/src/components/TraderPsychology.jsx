import { useEffect, useMemo, useRef, useState } from "react";

const STYLES = `
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

  .tp-root {
    width: 100%;
    min-height: 100%;
    background: #0B0F19;
    color: #ffffff;
    font-family: 'Inter', sans-serif;
    padding: 18px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .tp-card {
    background: #151A24;
    border: 1px solid #252C3A;
    border-radius: 8px;
    box-shadow: 0 14px 40px rgba(0, 0, 0, 0.18);
    transition: transform 0.18s ease, border-color 0.18s ease, background 0.18s ease;
  }

  .tp-card:hover {
    transform: translateY(-1px);
    border-color: #344056;
    background: #171d29;
  }

  .tp-top {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 18px;
    align-items: center;
    padding: 20px;
  }

  .tp-title-block {
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 0;
  }

  .tp-title-row {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .tp-title {
    font-size: 24px;
    line-height: 1.15;
    font-weight: 800;
    margin: 0;
  }

  .tp-live-pill {
    height: 24px;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 0 9px;
    border-radius: 8px;
    color: #00C087;
    background: rgba(0, 192, 135, 0.1);
    border: 1px solid rgba(0, 192, 135, 0.22);
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
  }

  .tp-live-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: #00C087;
    box-shadow: 0 0 0 4px rgba(0, 192, 135, 0.12);
  }

  .tp-subtitle {
    color: #9AA4B2;
    font-size: 13px;
    line-height: 1.45;
    max-width: 720px;
  }

  .tp-updated {
    color: #687386;
    font-size: 12px;
    font-weight: 600;
  }

  .tp-updated.error {
    color: #F6465D;
  }

  .tp-score-zone {
    display: grid;
    grid-template-columns: auto minmax(150px, 220px);
    gap: 18px;
    align-items: center;
  }

  .tp-ring {
    --score: 0;
    --ring-color: #3B82F6;
    width: 132px;
    height: 132px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    background:
      radial-gradient(circle at center, #151A24 58%, transparent 59%),
      conic-gradient(var(--ring-color) calc(var(--score) * 1%), #252C3A 0);
    transition: background 0.45s ease;
  }

  .tp-ring-inner {
    width: 96px;
    height: 96px;
    border-radius: 50%;
    background: #0B0F19;
    border: 1px solid #252C3A;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }

  .tp-ring-value {
    font-size: 28px;
    font-weight: 800;
    line-height: 1;
  }

  .tp-ring-label {
    margin-top: 5px;
    color: #9AA4B2;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
  }

  .tp-grade-card {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }

  .tp-score-label {
    color: #9AA4B2;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
  }

  .tp-grade {
    width: fit-content;
    max-width: 100%;
    min-height: 34px;
    display: inline-flex;
    align-items: center;
    padding: 0 12px;
    border-radius: 8px;
    background: rgba(59, 130, 246, 0.12);
    border: 1px solid rgba(59, 130, 246, 0.28);
    color: #dbeafe;
    font-size: 16px;
    font-weight: 800;
  }

  .tp-grade-note {
    color: #9AA4B2;
    font-size: 12px;
    line-height: 1.45;
  }

  .tp-factor-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
  }

  .tp-factor {
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 13px;
    min-width: 0;
  }

  .tp-factor-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
  }

  .tp-factor-name {
    display: flex;
    align-items: center;
    gap: 7px;
    color: #ffffff;
    font-size: 14px;
    font-weight: 800;
  }

  .tp-info {
    position: relative;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    background: #252C3A;
    color: #9AA4B2;
    font-size: 10px;
    font-weight: 800;
    cursor: default;
  }

  .tp-info:hover::after {
    content: attr(data-tip);
    position: absolute;
    z-index: 5;
    left: 50%;
    bottom: calc(100% + 8px);
    transform: translateX(-50%);
    width: max-content;
    max-width: 240px;
    white-space: normal;
    padding: 8px 10px;
    border-radius: 8px;
    background: #0B0F19;
    border: 1px solid #252C3A;
    color: #E5E7EB;
    font-size: 11px;
    font-weight: 600;
    line-height: 1.35;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
  }

  .tp-factor-score {
    font-size: 24px;
    font-weight: 800;
    line-height: 1;
    color: var(--factor-color);
  }

  .tp-score-stack {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 5px;
  }

  .tp-prev-value {
    color: #687386;
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
  }

  .tp-delta-pill {
    width: fit-content;
    min-height: 24px;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 0 8px;
    border-radius: 7px;
    color: var(--delta-color);
    background: color-mix(in srgb, var(--delta-color) 13%, transparent);
    border: 1px solid color-mix(in srgb, var(--delta-color) 32%, transparent);
    font-size: 12px;
    font-weight: 800;
    white-space: nowrap;
  }

  .tp-progress-track {
    width: 100%;
    height: 8px;
    border-radius: 999px;
    overflow: hidden;
    background: #252C3A;
  }

  .tp-progress-fill {
    width: calc(var(--score) * 1%);
    height: 100%;
    border-radius: inherit;
    background: var(--factor-color);
    transition: width 0.55s ease;
  }

  .tp-factor-desc {
    color: #9AA4B2;
    font-size: 12px;
    line-height: 1.45;
    min-height: 34px;
  }

  .tp-factor-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    color: #687386;
    font-size: 12px;
    font-weight: 700;
  }

  .tp-trend {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--trend-color);
  }

  .tp-trend-icon {
    width: 0;
    height: 0;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
  }

  .tp-trend-icon.up { border-bottom: 8px solid currentColor; }
  .tp-trend-icon.down { border-top: 8px solid currentColor; }
  .tp-trend-icon.flat {
    width: 10px;
    height: 2px;
    border: 0;
    background: currentColor;
  }

  .tp-bottom {
    display: grid;
    grid-template-columns: minmax(0, 1.35fr) minmax(280px, 0.65fr);
    gap: 14px;
  }

  .tp-panel {
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    min-width: 0;
  }

  .tp-panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }

  .tp-panel-title {
    color: #ffffff;
    font-size: 15px;
    font-weight: 800;
  }

  .tp-panel-meta {
    color: #687386;
    font-size: 12px;
    font-weight: 700;
  }

  .tp-timeline {
    display: flex;
    flex-direction: column;
    gap: 9px;
  }

  .tp-event {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto;
    gap: 10px;
    align-items: center;
    padding: 10px 12px;
    border-radius: 8px;
    background: #0B0F19;
    border: 1px solid #252C3A;
  }

  .tp-event-badge {
    width: 42px;
    height: 22px;
    border-radius: 7px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 10px;
    font-weight: 800;
  }

  .tp-event.ok .tp-event-badge {
    color: #00C087;
    background: rgba(0, 192, 135, 0.1);
  }

  .tp-event.warn .tp-event-badge {
    color: #F6465D;
    background: rgba(246, 70, 93, 0.1);
  }

  .tp-event-text {
    min-width: 0;
    color: #E5E7EB;
    font-size: 13px;
    font-weight: 700;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .tp-event-time {
    color: #687386;
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
  }

  .tp-recs {
    display: flex;
    flex-direction: column;
    gap: 9px;
  }

  .tp-rec {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 8px;
    background: #0B0F19;
    border: 1px solid #252C3A;
    color: #E5E7EB;
    font-size: 13px;
    line-height: 1.35;
    font-weight: 650;
  }

  .tp-rec-index {
    width: 20px;
    height: 20px;
    border-radius: 6px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    background: rgba(59, 130, 246, 0.12);
    color: #93C5FD;
    font-size: 11px;
    font-weight: 800;
  }

  .tp-risk {
    padding: 18px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .tp-risk-summary {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
  }

  .tp-risk-summary-card {
    min-width: 0;
    min-height: 76px;
    padding: 12px;
    border-radius: 8px;
    background: #0B0F19;
    border: 1px solid #252C3A;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }

  .tp-risk-summary-card span {
    color: #687386;
    font-size: 10px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.45px;
  }

  .tp-risk-summary-card strong {
    margin-top: 8px;
    color: #E5E7EB;
    font-size: 18px;
    line-height: 1.1;
    font-weight: 850;
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
  }

  .tp-risk-summary-card.cooldown-active {
    border-color: rgba(242, 153, 74, 0.55);
    background: rgba(242, 153, 74, 0.08);
  }

  .tp-risk-summary-card.cooldown-active strong {
    color: #F2994A;
  }

  .tp-risk-summary-card.cooldown-ready {
    border-color: rgba(0, 192, 135, 0.45);
    background: rgba(0, 192, 135, 0.08);
  }

  .tp-risk-summary-card.cooldown-ready strong {
    color: #00C087;
  }

  .tp-risk-status {
    width: fit-content;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    margin-top: 8px;
    color: inherit;
    font-size: 10px;
    font-weight: 850;
    text-transform: uppercase;
    letter-spacing: 0.35px;
  }

  .tp-risk-status::before {
    content: "";
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: currentColor;
  }

  .tp-risk-levels {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }

  .tp-risk-level-card {
    min-height: 54px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 12px;
    border-radius: 8px;
    background: #0B0F19;
    border: 1px solid #252C3A;
    color: #687386;
    font-size: 13px;
    font-weight: 800;
    transition: border-color 0.18s ease, background 0.18s ease, color 0.18s ease;
  }

  .tp-risk-level-card.active {
    color: #ffffff;
    border-color: var(--level-color);
    background: color-mix(in srgb, var(--level-color) 12%, #0B0F19);
  }

  .tp-risk-level-dot {
    width: 9px;
    height: 9px;
    border-radius: 999px;
    background: var(--level-color);
    box-shadow: 0 0 0 4px color-mix(in srgb, var(--level-color) 14%, transparent);
    flex-shrink: 0;
  }

  .tp-risk-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }

  .tp-risk-section {
    background: #0B0F19;
    border: 1px solid #252C3A;
    border-radius: 8px;
    padding: 13px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }

  .tp-risk-section.wide {
    grid-column: 1 / -1;
  }

  .tp-risk-section-title {
    color: #ffffff;
    font-size: 13px;
    font-weight: 800;
    letter-spacing: 0.1px;
  }

  .tp-risk-permissions {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }

  .tp-risk-metric {
    min-width: 0;
    padding: 9px;
    border-radius: 7px;
    background: #151A24;
    border: 1px solid #252C3A;
  }

  .tp-risk-metric span {
    display: block;
    color: #687386;
    font-size: 10px;
    font-weight: 800;
    text-transform: uppercase;
    line-height: 1.3;
  }

  .tp-risk-metric strong {
    display: block;
    margin-top: 5px;
    color: #E5E7EB;
    font-size: 12px;
    font-weight: 800;
    overflow-wrap: anywhere;
  }

  .tp-clean-progress {
    display: flex;
    flex-direction: column;
    gap: 7px;
    margin-top: 2px;
  }

  .tp-clean-progress-row {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    color: #9AA4B2;
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
  }

  .tp-clean-track {
    width: 100%;
    height: 8px;
    border-radius: 999px;
    overflow: hidden;
    background: #252C3A;
  }

  .tp-clean-fill {
    height: 100%;
    border-radius: inherit;
    background: linear-gradient(90deg, var(--level-color), #3B82F6);
    width: var(--clean-progress);
    transition: width 0.28s ease;
  }

  .tp-risk-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .tp-risk-list-item {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    color: #E5E7EB;
    font-size: 12px;
    line-height: 1.4;
    font-weight: 650;
  }

  .tp-risk-list-item::before {
    content: "";
    width: 6px;
    height: 6px;
    margin-top: 6px;
    border-radius: 999px;
    background: var(--level-color, #3B82F6);
    flex-shrink: 0;
  }

  .tp-risk-flow {
    display: flex;
    align-items: center;
    gap: 10px;
    color: #E5E7EB;
    font-size: 13px;
    font-weight: 800;
    flex-wrap: wrap;
  }

  .tp-risk-arrow {
    color: #687386;
    font-size: 16px;
  }

  .tp-empty {
    padding: 24px;
    text-align: center;
    color: #687386;
    background: #0B0F19;
    border: 1px dashed #252C3A;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 650;
  }

  @media (max-width: 1080px) {
    .tp-top,
    .tp-bottom {
      grid-template-columns: 1fr;
    }

    .tp-score-zone {
      justify-content: start;
    }

    .tp-factor-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .tp-risk-grid,
    .tp-risk-levels,
    .tp-risk-summary {
      grid-template-columns: 1fr;
    }
  }

  @media (max-width: 720px) {
    .tp-root {
      padding: 12px;
    }

    .tp-top,
    .tp-panel,
    .tp-factor {
      padding: 14px;
    }

    .tp-factor-grid,
    .tp-score-zone {
      grid-template-columns: 1fr;
    }

    .tp-ring {
      width: 118px;
      height: 118px;
    }

    .tp-event {
      grid-template-columns: auto minmax(0, 1fr);
    }

    .tp-event-time {
      grid-column: 2;
    }

    .tp-risk-permissions {
      grid-template-columns: 1fr;
    }
  }
`;

const FACTORS = [
  {
    key: "discipline",
    name: "Discipline",
    goodHigh: true,
    tip: "Planning quality: stop loss, take profit, stable size, stable leverage, and patient entries.",
    desc: "Measures whether trades follow a repeatable plan instead of impulsive execution.",
  },
  {
    key: "fomo",
    name: "FOMO",
    goodHigh: false,
    tip: "Fear-of-missing-out pressure from quick re-entry, chasing size, leverage increases, and same-side streaks.",
    desc: "Tracks chasing behavior and pressure to enter immediately after recent trades.",
  },
  {
    key: "emotional",
    name: "Emotional",
    goodHigh: false,
    tip: "Detects unstable sizing, leverage doubling, rapid side switching, and sharp PnL swings.",
    desc: "Highlights reactive trading patterns that often appear after volatility or frustration.",
  },
  {
    key: "revenge",
    name: "Revenge",
    goodHigh: false,
    tip: "Measures immediate re-entry, higher size, or higher leverage after a losing trade.",
    desc: "Captures attempts to quickly recover losses with more aggressive follow-up trades.",
  },
  {
    key: "overtrading",
    name: "Overtrading",
    goodHigh: false,
    tip: "Scores trade frequency, trades per day, and clustered entries within two minutes.",
    desc: "Monitors excessive activity and clustering that can degrade decision quality.",
  },
  {
    key: "risk",
    name: "Risk",
    goodHigh: false,
    tip: "Evaluates stop-loss usage, extreme leverage, larger size increases, and losing streaks.",
    desc: "Represents exposure from leverage, missing protection, bigger sizing, and loss streaks.",
  },
];

const EMPTY_PREDICTION = {
  discipline: 0,
  fomo: 0,
  emotional: 0,
  revenge: 0,
  overtrading: 0,
  risk: 0,
  performanceScore: 0,
  previousPerformanceScore: 0,
  previousFactors: {},
  factorChanges: {},
  performanceChange: 0,
};

function clampScore(value, fallback = 0) {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) return fallback;
  return Math.max(0, Math.min(100, parsed));
}

function normalizePrediction(prediction = {}) {
  const previousFactors = prediction.previousFactors ?? {};
  const factorChanges = prediction.factorChanges ?? {};

  return {
    discipline: clampScore(prediction.discipline),
    fomo: clampScore(prediction.fomo),
    emotional: clampScore(prediction.emotional),
    revenge: clampScore(prediction.revenge),
    overtrading: clampScore(prediction.overtrading),
    risk: clampScore(prediction.risk),
    performanceScore: clampScore(
      prediction.performanceScore
      ?? prediction.psychologyPerformance
      ?? prediction.performance_score
    ),
    previousPerformanceScore: clampScore(
      prediction.previousPerformanceScore
      ?? prediction.previousPsychologyPerformance
    ),
    previousFactors,
    factorChanges,
    performanceChange: Number(prediction.performanceChange ?? 0) || 0,
  };
}

function computeFallbackOverall(scores) {
  return clampScore(
    (0.30 * scores.discipline)
    + (0.15 * (100 - scores.fomo))
    + (0.15 * (100 - scores.emotional))
    + (0.15 * (100 - scores.revenge))
    + (0.10 * (100 - scores.overtrading))
    + (0.15 * (100 - scores.risk))
  );
}

function hasValue(value) {
  return value !== undefined && value !== null && value !== "" && value !== "-";
}

function parseTime(value) {
  if (!hasValue(value)) return 0;
  const parsed = new Date(value).getTime();
  return Number.isFinite(parsed) ? parsed : 0;
}

function getQuantity(trade) {
  return Number(trade.qty ?? trade.quantity ?? 0) || 0;
}

function getLeverage(trade) {
  return Number(trade.leverage ?? 0) || 0;
}

function getTradeTime(trade) {
  return parseTime(trade.closed) || parseTime(trade.placed);
}

function formatTimestamp(value) {
  const ms = parseTime(value);
  if (!ms) return "No completed trades";
  return new Date(ms).toLocaleString(undefined, {
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function scoreColor(score, goodHigh) {
  if (goodHigh) {
    if (score >= 75) return "#00C087";
    if (score >= 55) return "#3B82F6";
    return "#F6465D";
  }

  if (score <= 30) return "#00C087";
  if (score <= 60) return "#3B82F6";
  return "#F6465D";
}

function overallColor(score) {
  if (score >= 80) return "#00C087";
  if (score >= 60) return "#3B82F6";
  return "#F6465D";
}

function getGrade(score) {
  if (score >= 90) return "Elite";
  if (score >= 80) return "Excellent";
  if (score >= 70) return "Good";
  if (score >= 60) return "Average";
  if (score >= 40) return "Needs Improvement";
  return "High Risk Trader";
}

function formatDelta(value) {
  const parsed = Number(value) || 0;
  const rounded = Math.round(parsed * 10) / 10;
  return `${rounded > 0 ? "+" : ""}${rounded.toFixed(1)}`;
}

function deltaTone(delta, goodHigh = true) {
  const parsed = Number(delta) || 0;
  if (parsed === 0) return { trend: "flat", color: "#687386", label: "0.0" };
  const improved = goodHigh ? parsed > 0 : parsed < 0;
  return {
    trend: parsed > 0 ? "up" : "down",
    color: improved ? "#00C087" : "#F6465D",
    label: formatDelta(parsed),
  };
}

function getExitLabel(trade) {
  const reason = String(trade.exitReason || "").toLowerCase();
  if (reason.includes("take profit") || reason.includes("tp")) return "Take Profit executed";
  if (reason.includes("stop loss") || reason.includes("sl")) return "Stop Loss executed";
  if (reason.includes("manual")) return "Trade closed manually";
  return "Trade closed";
}

function buildBehaviorTimeline(completedTrades) {
  const sorted = [...completedTrades].sort((left, right) => getTradeTime(left) - getTradeTime(right));
  const events = [];
  let winStreak = 0;
  let lossStreak = 0;

  sorted.forEach((trade, index) => {
    const previous = sorted[index - 1];
    const pnl = Number(trade.pnl ?? 0) || 0;
    const time = trade.closed || trade.placed;
    const exitLabel = getExitLabel(trade);
    const tradeId = trade.id ?? index;

    events.push({
      key: `${tradeId}-close`,
      tone: pnl >= 0 ? "ok" : "warn",
      badge: pnl >= 0 ? "WIN" : "LOSS",
      text: `${exitLabel} for ${pnl >= 0 ? "+" : ""}${pnl.toFixed(2)} PnL`,
      time,
    });

    if (previous) {
      const previousLeverage = getLeverage(previous);
      const leverage = getLeverage(trade);
      const reentrySeconds = (parseTime(trade.placed) - parseTime(previous.closed)) / 1000;

      if (previousLeverage > 0 && leverage - previousLeverage >= 5) {
        events.push({
          key: `${tradeId}-leverage`,
          tone: "warn",
          badge: "LEV",
          text: `Large leverage increase from ${previousLeverage}x to ${leverage}x`,
          time,
        });
      }

      if (reentrySeconds >= 0 && reentrySeconds <= 120) {
        events.push({
          key: `${tradeId}-reentry`,
          tone: "warn",
          badge: "FAST",
          text: "Rapid re-entry after the previous close",
          time,
        });
      }

      const previousQuantity = getQuantity(previous);
      const quantity = getQuantity(trade);
      if (previousQuantity > 0 && quantity / previousQuantity >= 1.75) {
        events.push({
          key: `${tradeId}-size`,
          tone: "warn",
          badge: "SIZE",
          text: `Position size increased from ${previousQuantity} to ${quantity}`,
          time,
        });
      }
    }

    if (pnl > 0) {
      winStreak += 1;
      lossStreak = 0;
    } else if (pnl < 0) {
      lossStreak += 1;
      winStreak = 0;
    } else {
      winStreak = 0;
      lossStreak = 0;
    }

    if (winStreak >= 3) {
      events.push({
        key: `${tradeId}-wins`,
        tone: "ok",
        badge: "RUN",
        text: `Winning streak reached ${winStreak} trades`,
        time,
      });
    }

    if (lossStreak >= 3) {
      events.push({
        key: `${tradeId}-losses`,
        tone: "warn",
        badge: "RUN",
        text: `Losing streak reached ${lossStreak} trades`,
        time,
      });
    }
  });

  return events.slice(-8).reverse();
}

function buildRecommendations(scores, completedCount) {
  const recs = [];

  if (scores.risk > 45) recs.push("Reduce leverage and avoid stacking risk after losing streaks.");
  if (scores.discipline < 72) recs.push("Use stop loss and take profit before entering each position.");
  if (scores.revenge > 25) recs.push("Avoid immediate re-entry after losses; wait at least 30 minutes.");
  if (scores.fomo > 35) recs.push("Wait for planned setups instead of entering within two minutes.");
  if (scores.overtrading > 35) recs.push("Take fewer trades and limit clustered entries during the same session.");
  if (scores.emotional > 35) recs.push("Keep position size and leverage consistent across trades.");
  if (completedCount === 0) recs.push("Complete trades with clear TP, SL, and sizing to unlock psychology analytics.");

  return [
    ...recs,
    "Review your last trade before placing the next one.",
    "Keep a fixed risk percentage per trade.",
  ].slice(0, 5);
}

function useCountUp(value) {
  const [displayValue, setDisplayValue] = useState(value);
  const displayValueRef = useRef(value);

  useEffect(() => {
    let frameId = 0;
    const start = displayValueRef.current;
    const end = value;
    const startedAt = performance.now();
    const duration = 450;

    function tick(now) {
      const progress = Math.min(1, (now - startedAt) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      const nextValue = start + (end - start) * eased;
      displayValueRef.current = nextValue;
      setDisplayValue(nextValue);
      if (progress < 1) frameId = requestAnimationFrame(tick);
    }

    frameId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameId);
  }, [value]);

  return displayValue;
}

function OverallScore({ score, grade, previousScore = 0, lastChange = 0 }) {
  const animatedScore = useCountUp(score);
  const rounded = Math.round(animatedScore);
  const color = overallColor(score);
  const delta = deltaTone(lastChange, true);

  return (
    <div className="tp-score-zone">
      <div className="tp-ring" style={{ "--score": animatedScore, "--ring-color": color }}>
        <div className="tp-ring-inner">
          <div className="tp-ring-value">{rounded}</div>
          <div className="tp-ring-label">Overall</div>
        </div>
      </div>

      <div className="tp-grade-card">
        <div className="tp-score-label">Overall Score</div>
        <div className="tp-grade" style={{ color, borderColor: `${color}55`, background: `${color}18` }}>
          {grade}
        </div>
        <div className="tp-prev-value">Previous {Math.round(previousScore)}%</div>
        <span className="tp-delta-pill" style={{ "--delta-color": delta.color }}>
          <span className={`tp-trend-icon ${delta.trend}`} />
          {delta.label}
        </span>
        <div className="tp-grade-note">
          Composite score balances discipline against FOMO, emotional trading, revenge, overtrading, and risk.
        </div>
      </div>
    </div>
  );
}

function levelColor(color) {
  if (color === "green") return "#00C087";
  if (color === "yellow") return "#FACC15";
  if (color === "red") return "#F6465D";
  return "#3B82F6";
}

function formatMoney(value) {
  return Number(value || 0).toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
}

function formatCooldown(seconds) {
  const safeSeconds = Math.max(0, Math.floor(Number(seconds) || 0));
  const minutes = Math.floor(safeSeconds / 60);
  const remainingSeconds = safeSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(remainingSeconds).padStart(2, "0")}`;
}

function RiskManagementPanel({ riskStatus, loading = false, error = "" }) {
  const presentation = riskStatus?.presentation;
  const activeLevel = presentation?.activeLevel;
  const activeColor = levelColor(activeLevel?.color);
  const progression = presentation?.levelProgression;
  const cleanTrades = Number(progression?.consecutiveCleanTrades || 0);
  const requiredCleanTrades = Number(progression?.requiredCleanTrades || 10) || 10;
  const cleanProgress = Math.min(100, Math.max(0, (cleanTrades / requiredCleanTrades) * 100));
  const [cooldownRemaining, setCooldownRemaining] = useState(0);
  const availability = riskStatus?.tradingAvailability || {};
  const cooldownActive = cooldownRemaining > 0;

  useEffect(() => {
    setCooldownRemaining(Number(riskStatus?.cooldown?.remainingSeconds ?? 0));
  }, [riskStatus?.cooldown?.remainingSeconds]);

  useEffect(() => {
    if (cooldownRemaining <= 0) return undefined;
    const timer = window.setInterval(() => {
      setCooldownRemaining((remaining) => Math.max(0, remaining - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldownRemaining]);

  const permissionsData = riskStatus?.tradingPermissions || riskStatus?.permissions || {};
  const restrictionsData = riskStatus?.tradingRestrictions || riskStatus?.restrictions || [];
  const recommendations = riskStatus?.recommendations || riskStatus?.presentation?.recommendations || [];
  const allowedLeverageText = Array.isArray(permissionsData.allowedLeverage)
    ? `${permissionsData.allowedLeverage.join(", ")}x`
    : permissionsData.allowedLeverage ?? riskStatus?.rules?.allowedLeverage ?? "—";
  const riskPerTradeText =
    riskStatus?.riskPerTrade ?? riskStatus?.riskPerTradePct ?? riskStatus?.rules?.riskPerTradePct ?? "—";
  const capitalAllocationText =
    riskStatus?.capitalAllocation ?? riskStatus?.capitalAllocationPct ?? riskStatus?.rules?.capitalAllocationPct ?? "—";
  const currentTraderLevel =
    riskStatus?.traderLevel ?? riskStatus?.level ?? activeLevel?.label ?? "—";
  const currentEmaText = riskStatus?.currentEma ?? riskStatus?.emaScore ?? riskStatus?.ema ?? 0;
  const currentOverallScoreText = riskStatus?.overallScore ?? riskStatus?.currentOverallScore ?? 0;
  const validationReason = riskStatus?.violationReason || riskStatus?.tradingAvailability?.reason || null;

  return (
    <section className="tp-card tp-risk" style={{ "--level-color": activeColor }}>
      <div className="tp-panel-head">
        <div className="tp-panel-title">AI Risk Management</div>
        <div className="tp-panel-meta">
          {loading ? "Loading" : currentTraderLevel}
        </div>
      </div>

      {error ? (
        <div className="tp-empty">{error}</div>
      ) : !presentation ? (
        <div className="tp-empty">Risk Management state will load from the backend.</div>
      ) : (
        <>
          <div className="tp-risk-summary">
            <div className="tp-risk-summary-card">
              <span>Current Trader Level</span>
              <strong>{currentTraderLevel}</strong>
            </div>
            <div className="tp-risk-summary-card">
              <span>Current EMA</span>
              <strong>{Math.round(Number(currentEmaText || 0))}/100</strong>
            </div>
            <div className="tp-risk-summary-card">
              <span>Current Overall Score</span>
              <strong>{Math.round(Number(currentOverallScoreText || 0))}/100</strong>
            </div>
            <div className="tp-risk-summary-card">
              <span>Allowed Leverage</span>
              <strong>{allowedLeverageText}</strong>
            </div>
            <div className="tp-risk-summary-card">
              <span>Risk Per Trade</span>
              <strong>{riskPerTradeText === "—" ? "—" : `${riskPerTradeText}%`}</strong>
            </div>
            <div className="tp-risk-summary-card">
              <span>Capital Allocation</span>
              <strong>{capitalAllocationText === "—" ? "—" : `${capitalAllocationText}%`}</strong>
            </div>
            <div className={`tp-risk-summary-card ${cooldownActive ? "cooldown-active" : "cooldown-ready"}`}>
              <span>Cooldown</span>
              <strong>{cooldownActive ? formatCooldown(cooldownRemaining || Number(availability.remainingSeconds || 0)) : "READY"}</strong>
              <div className="tp-risk-status">
                {cooldownActive ? (availability.reason || "Cooldown Active") : (availability.message || "Trading is available")}
              </div>
            </div>
            <div className="tp-risk-summary-card">
              <span>Trading Status</span>
              <strong>{riskStatus?.tradingStatus ?? riskStatus?.tradingAvailability?.status ?? "unknown"}</strong>
            </div>
          </div>

          <div className="tp-risk-summary">
            <div className="tp-risk-summary-card">
              <span>Permissions</span>
              <div style={{ marginTop: 8, whiteSpace: "pre-wrap", lineHeight: 1.4 }}>
                {Object.entries(permissionsData).map(([key, value]) => (
                  <div key={key}>{`${String(key).replace(/([A-Z])/g, " $1")} : ${Array.isArray(value) ? value.join(", ") : String(value)}`}</div>
                ))}
              </div>
            </div>
            <div className="tp-risk-summary-card">
              <span>Restrictions</span>
              <div style={{ marginTop: 8, whiteSpace: "pre-wrap", lineHeight: 1.4 }}>
                {Array.isArray(restrictionsData) && restrictionsData.length > 0
                  ? restrictionsData.map((restriction, index) => (
                      <div key={`${restriction}-${index}`}>{restriction}</div>
                    ))
                  : "None"}
              </div>
            </div>
            <div className="tp-risk-summary-card" style={{ gridColumn: "span 2" }}>
              <span>Recommendations</span>
              <div style={{ marginTop: 8, whiteSpace: "pre-wrap", lineHeight: 1.4 }}>
                {recommendations.length > 0
                  ? recommendations.map((recommendation, index) => (
                      <div key={`${recommendation}-${index}`}>{recommendation}</div>
                    ))
                  : "No recommendations"}
              </div>
            </div>
          </div>
          {validationReason ? (
            <div className="tp-risk-error" style={{ marginTop: 16, color: "#F6465D" }}>
              Validation reason: {validationReason}
            </div>
          ) : null}

          <div className="tp-risk-levels">
            {(presentation.levels || []).map((level) => (
              <div
                className={`tp-risk-level-card ${level.active ? "active" : ""}`}
                style={{ "--level-color": levelColor(level.color) }}
                key={level.key}
              >
                <span>{level.label}</span>
                <span className="tp-risk-level-dot" />
              </div>
            ))}
          </div>

          <div className="tp-risk-grid">
            <section className="tp-risk-section wide">
              <div className="tp-risk-section-title">Trading Permissions</div>
              <div className="tp-risk-permissions">
                {(presentation.tradingPermissions || []).map((item) => (
                  <div className="tp-risk-metric" key={item.label}>
                    <span>{item.label}</span>
                    <strong>{item.value}</strong>
                  </div>
                ))}
              </div>
            </section>

            <section className="tp-risk-section">
              <div className="tp-risk-section-title">Why You Are In This Level</div>
              <div className="tp-risk-list">
                {(activeLevel?.reason || []).map((reason) => (
                  <div className="tp-risk-list-item" key={reason}>{reason}</div>
                ))}
              </div>
            </section>

            <section className="tp-risk-section">
              <div className="tp-risk-section-title">Trading Restrictions</div>
              <div className="tp-risk-list">
                {(presentation.tradingRestrictions || []).map((restriction) => (
                  <div className="tp-risk-list-item" key={restriction}>{restriction}</div>
                ))}
              </div>
            </section>

            <section className="tp-risk-section">
              <div className="tp-risk-section-title">Recommendations</div>
              <div className="tp-risk-list">
                {(presentation.recommendations || []).map((recommendation) => (
                  <div className="tp-risk-list-item" key={recommendation}>{recommendation}</div>
                ))}
              </div>
            </section>

            <section className="tp-risk-section">
              <div className="tp-risk-section-title">Level Progression</div>
              <div className="tp-risk-flow">
                <span>{progression?.currentLevelLabel || activeLevel?.label}</span>
                {progression?.nextLevel && (
                  <>
                    <span className="tp-risk-arrow">to</span>
                    <span>{progression.nextLevel}</span>
                  </>
                )}
              </div>
              <div className="tp-clean-progress" style={{ "--clean-progress": `${cleanProgress}%` }}>
                <div className="tp-clean-progress-row">
                  <span>Current Progress</span>
                  <span>{cleanTrades}/{requiredCleanTrades}</span>
                </div>
                <div className="tp-clean-track">
                  <div className="tp-clean-fill" />
                </div>
              </div>
              <div className="tp-risk-list">
                {(progression?.requirements || []).map((requirement) => (
                  <div className="tp-risk-list-item" key={requirement}>{requirement}</div>
                ))}
                <div className="tp-risk-list-item">
                  EMA samples: {cleanTrades}/{requiredCleanTrades}
                </div>
              </div>
            </section>
          </div>
        </>
      )}
    </section>
  );
}

function FactorCard({ factor, score, previousScore = 0, lastChange = 0 }) {
  const safeScore = clampScore(score);
  const animatedScore = useCountUp(safeScore);
  const color = scoreColor(safeScore, factor.goodHigh);
  const rounded = Math.round(animatedScore);

  const normalizedChange = Math.round((Number(lastChange) || 0) * 10) / 10;
  const trend = normalizedChange > 0 ? "up" : normalizedChange < 0 ? "down" : "flat";
  const improved = factor.goodHigh ? normalizedChange > 0 : normalizedChange < 0;
  const trendColor = normalizedChange === 0 ? "#687386" : improved ? "#00C087" : "#F6465D";
  const signedChange = formatDelta(normalizedChange);
  const trendLabel = trend === "flat" ? "Stable" : improved ? "Improved" : "Deteriorated";

  return (
    <article className="tp-card tp-factor" style={{ "--factor-color": color, "--score": animatedScore }}>
      <div className="tp-factor-head">
        <div className="tp-factor-name">
          {factor.name}
          <span className="tp-info" data-tip={factor.tip}>i</span>
        </div>
        <div className="tp-score-stack">
          <div className="tp-factor-score">{rounded}%</div>
          <div className="tp-prev-value">Prev {Math.round(previousScore)}%</div>
        </div>
      </div>

      <div className="tp-progress-track">
        <div className="tp-progress-fill" />
      </div>

      <div className="tp-factor-desc">{factor.desc}</div>

      <div className="tp-factor-foot">
        <span className="tp-trend" style={{ "--trend-color": trendColor }}>
          <span className={`tp-trend-icon ${trend}`} />
          {trendLabel}
        </span>
        <span style={{ color: trendColor }}>{signedChange}</span>
      </div>
    </article>
  );
}

export default function TraderPsychology({
  trades = [],
  prediction = EMPTY_PREDICTION,
  changes = {},
  completedCount = 0,
  lastUpdated = "",
  loading = false,
  error = "",
  riskStatus = null,
  riskLoading = false,
  riskError = "",
}) {
  const scores = useMemo(() => normalizePrediction(prediction), [prediction]);

  const completed = useMemo(
    () => trades.filter((trade) => String(trade.status).toLowerCase() === "filled"),
    [trades]
  );

  const analyzedCount = completedCount || completed.length;

  const hasPrediction = useMemo(() => {
    if (loading) return true;
    if (lastUpdated) return true;
    if (analyzedCount <= 0) return false;

    return (
      scores.performanceScore > 0
      || FACTORS.some((factor) => scores[factor.key] > 0)
    );
  }, [analyzedCount, lastUpdated, loading, scores]);

  const overall = useMemo(() => {
    if (scores.performanceScore > 0) {
      return Math.round(scores.performanceScore);
    }

    if (hasPrediction) {
      return Math.round(computeFallbackOverall(scores));
    }

    return 0;
  }, [hasPrediction, scores]);

  const grade = useMemo(() => getGrade(overall), [overall]);

  const recommendations = useMemo(
    () => buildRecommendations(scores, analyzedCount),
    [scores, analyzedCount]
  );

  const timelineEvents = useMemo(() => buildBehaviorTimeline(completed), [completed]);

  return (
    <>
      <style>{STYLES}</style>
      <section className="tp-root" aria-label="Trader Psychology Dashboard">
        <header className="tp-card tp-top">
          <div className="tp-title-block">
            <div className="tp-title-row">
              <h1 className="tp-title">Trader Psychology</h1>
              <span className="tp-live-pill">
                <span className="tp-live-dot" />
                Live Analytics
              </span>
            </div>
            <div className="tp-subtitle">
              Institutional-style behavior scoring from completed trade journal activity.
            </div>
            <div className={`tp-updated ${error ? "error" : ""}`}>
              {loading
                ? "Refreshing prediction..."
                : error
                ? `Prediction error: ${error}`
                : lastUpdated
                ? `Last Updated: ${new Date(lastUpdated).toLocaleString()}`
                : hasPrediction
                ? "Prediction loaded"
                : "No prediction available"}
            </div>
          </div>

          <OverallScore
            score={hasPrediction ? overall : 0}
            grade={hasPrediction ? grade : "No Prediction"}
            previousScore={hasPrediction ? scores.previousPerformanceScore : 0}
            lastChange={hasPrediction ? scores.performanceChange : 0}
          />
        </header>

        {/* Backend Risk Summary (uses backend values only) */}
        <section className="tp-card tp-risk-summary" style={{ margin: "12px 0" }}>
          <div style={{ display: "flex", gap: 12, alignItems: "center", padding: 12 }}>
            <div style={{ flex: 1 }}>
              <div style={{ color: "#687386", fontSize: 12, fontWeight: 800 }}>Current Score</div>
              <div style={{ fontSize: 18, fontWeight: 850 }}>{Math.round(Number(riskStatus?.overallScore ?? riskStatus?.currentOverallScore ?? 0))}/100</div>
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ color: "#687386", fontSize: 12, fontWeight: 800 }}>EMA</div>
              <div style={{ fontSize: 18, fontWeight: 850 }}>{Math.round(Number(riskStatus?.currentEma ?? riskStatus?.ema ?? riskStatus?.emaScore ?? 0))}/100</div>
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ color: "#687386", fontSize: 12, fontWeight: 800 }}>Trader Level</div>
              <div style={{ fontSize: 18, fontWeight: 850 }}>{riskStatus?.traderLevel ?? riskStatus?.level ?? (riskStatus?.presentation?.activeLevel?.label) ?? "—"}</div>
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ color: "#687386", fontSize: 12, fontWeight: 800 }}>Cooldown</div>
              <div style={{ fontSize: 18, fontWeight: 850 }}>{riskStatus?.cooldownStatus ? "Active" : "Ready"}</div>
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ color: "#687386", fontSize: 12, fontWeight: 800 }}>Trading Status</div>
              <div style={{ fontSize: 18, fontWeight: 850 }}>{riskStatus?.tradingStatus ?? riskStatus?.tradingAvailability?.status ?? "unknown"}</div>
            </div>
          </div>
          <div style={{ padding: 12, borderTop: "1px solid #252C3A" }}>
            <div style={{ color: "#687386", fontSize: 12, fontWeight: 800 }}>Recommendations</div>
            <div style={{ marginTop: 8 }}>
              {(riskStatus?.recommendations || riskStatus?.presentation?.recommendations || []).slice(0,5).map((r, i) => (
                <div key={`${r}-${i}`} style={{ color: "#E5E7EB", fontWeight: 700, marginTop: 6 }}>{r}</div>
              ))}
              {((riskStatus?.recommendations || riskStatus?.presentation?.recommendations || []).length === 0) && (
                <div style={{ color: "#9AA4B2" }}>No recommendations</div>
              )}
            </div>
          </div>
        </section>

        <div className="tp-factor-grid">
          {FACTORS.map((factor) => (
            <FactorCard
              key={factor.key}
              factor={factor}
              score={hasPrediction ? scores[factor.key] : 0}
              previousScore={hasPrediction ? clampScore(scores.previousFactors?.[factor.key]) : 0}
              lastChange={changes[factor.key] ?? 0}
            />
          ))}
        </div>

        <RiskManagementPanel
          riskStatus={riskStatus}
          loading={riskLoading}
          error={riskError}
        />

        <div className="tp-bottom">
          <section className="tp-card tp-panel">
            <div className="tp-panel-head">
              <div className="tp-panel-title">Behavior Timeline</div>
              <div className="tp-panel-meta">{analyzedCount} filled trades analyzed</div>
            </div>

            {timelineEvents.length > 0 ? (
              <div className="tp-timeline">
                {timelineEvents.map((event) => (
                  <div className={`tp-event ${event.tone}`} key={event.key}>
                    <span className="tp-event-badge">{event.badge}</span>
                    <span className="tp-event-text">{event.text}</span>
                    <span className="tp-event-time">{formatTimestamp(event.time)}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="tp-empty">
                Completed filled trades will appear here once the journal updates.
              </div>
            )}
          </section>

          <aside className="tp-card tp-panel">
            <div className="tp-panel-head">
              <div className="tp-panel-title">Recommendations</div>
              <div className="tp-panel-meta">Top 5</div>
            </div>

            <div className="tp-recs">
              {recommendations.map((recommendation, index) => (
                <div className="tp-rec" key={`${recommendation}-${index}`}>
                  <span className="tp-rec-index">{index + 1}</span>
                  <span>{recommendation}</span>
                </div>
              ))}
            </div>
          </aside>
        </div>
      </section>
    </>
  );
}
