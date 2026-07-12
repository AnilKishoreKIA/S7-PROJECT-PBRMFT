export const BTCUSDT_TICK_SIZE = 0.1;
export const SUPPORTED_LEVERAGE = [1, 10, 25, 50, 100, 200];
export const DEFAULT_LEVERAGE = 1;

export function toNumber(value, fallback = 0) {
  if (value === null || value === undefined || value === "" || value === "-") {
    return fallback;
  }

  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export function toOptionalNumber(value) {
  if (value === null || value === undefined || value === "" || value === "-") {
    return null;
  }

  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function normalizeSide(side = "buy") {
  const normalized = String(side || "buy").trim().toLowerCase();
  return normalized === "sell" ? "sell" : "buy";
}

export function normalizeLeverage(value, fallback = DEFAULT_LEVERAGE) {
  const parsed = Math.trunc(toNumber(value, fallback));
  return SUPPORTED_LEVERAGE.includes(parsed) ? parsed : fallback;
}

export function calculateTradeValue({ price = 0, entryPrice, quantity = 0 } = {}) {
  const executionPrice = toNumber(entryPrice ?? price);
  const tradeQuantity = toNumber(quantity);
  return executionPrice * tradeQuantity;
}

export function calculateMarginUsed({
  tradeValue,
  price = 0,
  entryPrice,
  quantity = 0,
  leverage = DEFAULT_LEVERAGE,
} = {}) {
  const normalizedLeverage = normalizeLeverage(leverage);
  const notional = tradeValue ?? calculateTradeValue({ price, entryPrice, quantity });
  return toNumber(notional) / normalizedLeverage;
}

export function calculateTickValue({
  quantity = 0,
  tickSize = BTCUSDT_TICK_SIZE,
} = {}) {
  const tradeQuantity = toNumber(quantity);
  const contractTickSize = toNumber(tickSize, BTCUSDT_TICK_SIZE);

  return tradeQuantity * contractTickSize;
}

export function calculatePositionValue({ price = 0, entryPrice, quantity = 0 } = {}) {
  return calculateTradeValue({ price, entryPrice, quantity });
}

export function calculateUnrealizedPnl({
  side = "buy",
  entryPrice = 0,
  currentPrice = 0,
  quantity = 0,
} = {}) {
  const normalizedSide = normalizeSide(side);
  const direction = normalizedSide === "buy" ? 1 : -1;

  return (
    (toNumber(currentPrice) - toNumber(entryPrice))
    * toNumber(quantity)
    * direction
  );
}

export function calculatePositionPnl(position, currentPrice) {
  if (!position) return 0;

  const entryPrice = toNumber(position.entryPrice ?? position.fill ?? position.price);
  const price = toNumber(currentPrice, entryPrice);
  const quantity = toNumber(position.quantity ?? position.qty);

  return calculateUnrealizedPnl({
    side: position.side,
    entryPrice,
    currentPrice: price,
    quantity,
  });
}

export function calculateRealizedPnl(position, exitPrice) {
  return calculatePositionPnl(position, exitPrice);
}

export function calculateTradingMetrics({
  side = "buy",
  entryPrice = 0,
  currentPrice,
  quantity = 0,
  leverage = DEFAULT_LEVERAGE,
  tickSize = BTCUSDT_TICK_SIZE,
} = {}) {
  const normalizedSide = normalizeSide(side);
  const normalizedEntryPrice = toNumber(entryPrice);
  const normalizedCurrentPrice = toNumber(currentPrice, normalizedEntryPrice);
  const tradeQuantity = toNumber(quantity);
  const normalizedLeverage = normalizeLeverage(leverage);

  const tradeValue = calculateTradeValue({
    entryPrice: normalizedEntryPrice,
    quantity: tradeQuantity,
  });

  const marginUsed = calculateMarginUsed({
    tradeValue,
    leverage: normalizedLeverage,
  });

  const tickValue = calculateTickValue({
    quantity: tradeQuantity,
    tickSize,
  });

  const unrealizedPnl = calculateUnrealizedPnl({
    side: normalizedSide,
    entryPrice: normalizedEntryPrice,
    currentPrice: normalizedCurrentPrice,
    quantity: tradeQuantity,
  });

  return {
    side: normalizedSide,
    currentPrice: normalizedCurrentPrice,
    entryPrice: normalizedEntryPrice,
    quantity: tradeQuantity,
    qty: tradeQuantity,
    leverage: normalizedLeverage,
    tradeValue,
    positionValue: tradeValue,
    marginUsed,
    margin: marginUsed,
    tickSize,
    tickValue,
    unrealizedPnl,
  };
}

export function buildPositionSnapshot(position, currentPrice, tickSize = BTCUSDT_TICK_SIZE) {
  if (!position) return null;

  const entryPrice = toNumber(position.entryPrice ?? position.fill ?? position.price);
  const quantity = toNumber(position.quantity ?? position.qty);
  const leverage = normalizeLeverage(position.leverage);
  const side = normalizeSide(position.side);
  const takeProfit = toOptionalNumber(position.takeProfit);
  const stopLoss = toOptionalNumber(position.stopLoss);

  const metrics = calculateTradingMetrics({
    side,
    entryPrice,
    currentPrice,
    quantity,
    leverage,
    tickSize,
  });

  return {
    ...position,
    ...metrics,
    side,
    takeProfit,
    stopLoss,
    riskRewardRatio: toOptionalNumber(position.riskRewardRatio),
  };
}

export function buildOrderPreview({
  side = "buy",
  price = 0,
  quantity = 0,
  leverage = DEFAULT_LEVERAGE,
  tickSize = BTCUSDT_TICK_SIZE,
} = {}) {
  const normalizedSide = normalizeSide(side);

  const metrics = calculateTradingMetrics({
    side: normalizedSide,
    entryPrice: price,
    currentPrice: price,
    quantity,
    leverage,
    tickSize,
  });

  return {
    side: normalizedSide,
    ...metrics,
  };
}