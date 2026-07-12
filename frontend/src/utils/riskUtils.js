export function autoProtection(side, price, rules = {}) {
  const entry = Number(price);
  const ratio = Number(rules.riskRewardRatio || 2);
  if (!Number.isFinite(entry) || entry <= 0 || !Number.isFinite(ratio) || ratio <= 0) {
    return { takeProfit: "", stopLoss: "" };
  }

  const riskDistance = entry * 0.005;
  const rewardDistance = riskDistance * ratio;
  if (String(side).toLowerCase() === "sell") {
    return {
      takeProfit: Number((entry - rewardDistance).toFixed(2)),
      stopLoss: Number((entry + riskDistance).toFixed(2)),
    };
  }

  return {
    takeProfit: Number((entry + rewardDistance).toFixed(2)),
    stopLoss: Number((entry - riskDistance).toFixed(2)),
  };
}

export function riskRewardRatio(side, entryPrice, takeProfit, stopLoss) {
  const entry = Number(entryPrice);
  const tp = Number(takeProfit);
  const sl = Number(stopLoss);
  if (![entry, tp, sl].every(Number.isFinite)) return null;

  const shortSide = String(side).toLowerCase() === "sell";
  const risk = shortSide ? sl - entry : entry - sl;
  const reward = shortSide ? entry - tp : tp - entry;
  if (risk <= 0 || reward <= 0) return null;
  return reward / risk;
}
