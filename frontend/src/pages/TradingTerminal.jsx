import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import TradingViewChart from "../components/TradingViewChart";
import OrderPanel from "../components/OrderPanel";
import TradingJournal from "../components/TradingJournal";
import TraderPsychology from "../components/TraderPsychology";
import Reports from "../components/Reports";

import { useAuth } from "../hooks/useAuth";
import { subscribeBTCPrice } from "../services/priceService";
import {
  closeBackendTrade,
  getTradingState,
  openBackendTrade,
  updateBackendTradeProtection,
} from "../services/tradeService";
import { getAccountSummary } from "../services/accountService";
import { getLatestPsychology } from "../services/psychologyService";
import { getRiskManagementStatus } from "../services/riskManagementService";
import {
  buildOrderPreview,
  buildPositionSnapshot,
} from "../utils/tradingCalculations";

const INITIAL_BALANCE = 100000;
const DEFAULT_BTC_PRICE = 62000;
const EMPTY_ACCOUNT_STATE = {
  initialBalance: INITIAL_BALANCE,
  balance: INITIAL_BALANCE,
  currentBalance: INITIAL_BALANCE,
  availableBalance: INITIAL_BALANCE,
  availableMargin: INITIAL_BALANCE,
  usedMargin: 0,
  equity: INITIAL_BALANCE,
  realizedPnl: 0,
  unrealizedPnl: 0,
  totalProfit: 0,
  totalLoss: 0,
  winRate: 0,
  numberOfTrades: 0,
};
const PSYCHOLOGY_CACHE_PREFIX = "traderPsychology:";
const EMPTY_PSYCHOLOGY_PREDICTION = {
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

function optionalNumber(value) {
  return typeof value === "number" ? value : undefined;
}

function isFilledTrade(trade) {
  return String(trade.status).toLowerCase() === "filled";
}

function normalizeJournalTrades(trades = []) {
  return trades.map((trade) => ({
    ...trade,
    status: String(trade.status || "open").toLowerCase(),
  }));
}

function psychologyCacheKey(userId) {
  return `${PSYCHOLOGY_CACHE_PREFIX}${userId}`;
}

function readCachedPsychology(userId) {
  if (!userId) return null;
  try {
    const raw = localStorage.getItem(psychologyCacheKey(userId));
    const parsed = raw ? JSON.parse(raw) : null;
    return parsed?.prediction ? parsed : null;
  } catch {
    localStorage.removeItem(psychologyCacheKey(userId));
    return null;
  }
}

function writeCachedPsychology(userId, prediction, loadedAt) {
  if (!userId || !prediction) return;
  localStorage.setItem(
    psychologyCacheKey(userId),
    JSON.stringify({ prediction, loadedAt, savedAt: Date.now() })
  );
}

function hasCachedPsychology(userId) {
  return Boolean(readCachedPsychology(userId)?.prediction);
}

function normalizePsychologyPrediction(result = {}) {
  const previousFactors = result.previousFactors ?? result.previous_factors ?? {};
  const factorChanges = result.factorChanges ?? result.factor_changes ?? {};
  const performanceScore = Number(
    result.psychologyPerformance
    ?? result.performance_score
    ?? result.performanceScore
    ?? 0
  );

  return {
    discipline: Number(result.discipline ?? result.Discipline ?? 0),
    fomo: Number(result.fomo ?? result.FOMO ?? 0),
    emotional: Number(result.emotional ?? result.Emotional ?? 0),
    revenge: Number(result.revenge ?? result.Revenge ?? 0),
    overtrading: Number(result.overtrading ?? result.Overtrading ?? 0),
    risk: Number(result.risk ?? result.Risk ?? 0),
    performanceScore,
    previousPerformanceScore: Number(
      result.previousPsychologyPerformance
      ?? result.previousPerformanceScore
      ?? result.previous_performance_score
      ?? 0
    ),
    previousFactors,
    factorChanges,
    performanceChange: Number(
      result.performanceChange
      ?? result.performance_change
      ?? 0
    ),
  };
}

function getPredictionChanges(current, previous) {
  return Object.keys(EMPTY_PSYCHOLOGY_PREDICTION).reduce((changes, key) => {
    if (key === "previousFactors" || key === "factorChanges") return changes;
    if (key === "performanceScore" && Number.isFinite(Number(current.performanceChange))) {
      changes[key] = Number(current.performanceChange);
      return changes;
    }
    if (current.factorChanges && Number.isFinite(Number(current.factorChanges[key]))) {
      changes[key] = Number(current.factorChanges[key]);
      return changes;
    }
    changes[key] = previous ? Math.round(Number(current[key] ?? 0) - Number(previous[key] ?? 0)) : 0;
    return changes;
  }, {});
}

function formatUsd(value) {
  return Number(value || 0).toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function TradingTerminal() {
  const navigate = useNavigate();
  const { logout, user } = useAuth();
  const terminalRef = useRef(null);
  const startingBalance = Number(user?.initialBalance ?? user?.initial_balance ?? INITIAL_BALANCE) || INITIAL_BALANCE;
  const cachedPsychology = readCachedPsychology(user?.id);
  const [btcPrice, setBtcPrice] = useState(0);
  const [accountState, setAccountState] = useState({
    ...EMPTY_ACCOUNT_STATE,
    initialBalance: startingBalance,
    balance: Number(user?.balance ?? startingBalance) || startingBalance,
    currentBalance: Number(user?.balance ?? startingBalance) || startingBalance,
    availableBalance: Number(user?.availableBalance ?? user?.available_balance ?? startingBalance) || startingBalance,
    availableMargin: Number(user?.availableMargin ?? user?.available_margin ?? user?.available_balance ?? startingBalance) || startingBalance,
    usedMargin: Number(user?.usedMargin ?? user?.used_margin ?? 0) || 0,
    equity: Number(user?.equity ?? startingBalance) || startingBalance,
    realizedPnl: Number(user?.realizedPnl ?? user?.realized_pnl ?? 0) || 0,
    unrealizedPnl: Number(user?.unrealizedPnl ?? user?.unrealized_pnl ?? 0) || 0,
    totalProfit: Number(user?.totalProfit ?? user?.total_profit ?? 0) || 0,
    totalLoss: Number(user?.totalLoss ?? user?.total_loss ?? 0) || 0,
    winRate: Number(user?.winRate ?? user?.win_rate ?? 0) || 0,
    numberOfTrades: Number(user?.numberOfTrades ?? user?.number_of_trades ?? 0) || 0,
  });
  const [openPosition, setOpenPosition] = useState(null);
  const [trades, setTrades] = useState([]);
  const [topHeightPct, setTopHeightPct] = useState(70);
  const [bottomPanel, setBottomPanel] = useState("journal");
  const [psychologyPrediction, setPsychologyPrediction] = useState(
    cachedPsychology?.prediction ?? EMPTY_PSYCHOLOGY_PREDICTION
  );
  const [psychologyChanges, setPsychologyChanges] = useState(
    getPredictionChanges(cachedPsychology?.prediction ?? EMPTY_PSYCHOLOGY_PREDICTION, null)
  );
  const [psychologyLoadedAt, setPsychologyLoadedAt] = useState(cachedPsychology?.loadedAt ?? "");
  const [psychologyLoading, setPsychologyLoading] = useState(false);
  const [psychologyError, setPsychologyError] = useState("");
  const [riskStatus, setRiskStatus] = useState(null);
  const [riskLoading, setRiskLoading] = useState(false);
  const [riskError, setRiskError] = useState("");
  const [exitInProgress, setExitInProgress] = useState(false);
  const psychologyPayloadRef = useRef("");
  const psychologyRequestIdRef = useRef(0);
  const latestPredictionRef = useRef(cachedPsychology?.prediction ?? null);
  const exitInProgressRef = useRef(false);

  const applyPsychologyResult = useCallback(
    (result) => {
      const nextPrediction = normalizePsychologyPrediction(result);
      const loadedAt = new Date().toISOString();
      setPsychologyChanges(getPredictionChanges(nextPrediction, latestPredictionRef.current));
      latestPredictionRef.current = nextPrediction;
      setPsychologyPrediction(nextPrediction);
      setPsychologyLoadedAt(loadedAt);
      setPsychologyError("");
      writeCachedPsychology(user?.id, nextPrediction, loadedAt);
    },
    [user?.id]
  );

  const accountBalance = Number(accountState.balance ?? accountState.currentBalance ?? startingBalance) || startingBalance;
  const accountMargin = Number(accountState.usedMargin ?? 0) || 0;
  const unrealizedPnl = Number(accountState.unrealizedPnl ?? 0) || 0;
  const equity = Number(accountState.equity ?? accountBalance) || accountBalance;
  const availableMargin = Number(accountState.availableMargin ?? accountState.availableBalance ?? 0) || 0;
  const availableBalanceForOrder = Math.max(0, availableMargin);

  const refreshRiskStatus = useCallback(() => {
    if (!user?.id) return Promise.resolve(null);

    setRiskLoading(true);
    setRiskError("");
    return getRiskManagementStatus(user.id, accountBalance)
      .then((status) => {
        setRiskStatus(status);
        return status;
      })
      .catch((error) => {
        setRiskError(error.message ?? "Risk management unavailable.");
        return null;
      })
      .finally(() => {
        setRiskLoading(false);
      });
  }, [accountBalance, user?.id]);

  const applyTradingState = useCallback(
    (state, fallbackPrice = DEFAULT_BTC_PRICE) => {
      if (!state) return;

      const serverTrades = normalizeJournalTrades(Array.isArray(state.trades) ? state.trades : []);
      const openTrade = state.openPosition
        || serverTrades.find((trade) => String(trade.status).toLowerCase() === "open")
        || null;
      const account = state.account || {};
      const balance = Number(account.balance ?? startingBalance);
      const nextAccountState = {
        ...EMPTY_ACCOUNT_STATE,
        initialBalance: Number(account.initialBalance ?? account.initial_balance ?? startingBalance) || startingBalance,
        balance: Number.isFinite(balance) ? balance : startingBalance,
        currentBalance: Number(account.currentBalance ?? account.balance ?? startingBalance) || startingBalance,
        availableBalance: Number(account.availableBalance ?? account.available_balance ?? 0) || 0,
        availableMargin: Number(account.availableMargin ?? account.available_margin ?? account.available_balance ?? 0) || 0,
        usedMargin: Number(account.usedMargin ?? account.used_margin ?? 0) || 0,
        equity: Number(account.equity ?? balance ?? startingBalance) || startingBalance,
        realizedPnl: Number(account.realizedPnl ?? account.realized_pnl ?? 0) || 0,
        unrealizedPnl: Number(account.unrealizedPnl ?? account.unrealized_pnl ?? 0) || 0,
        totalProfit: Number(account.totalProfit ?? account.total_profit ?? 0) || 0,
        totalLoss: Number(account.totalLoss ?? account.total_loss ?? 0) || 0,
        winRate: Number(account.winRate ?? account.win_rate ?? 0) || 0,
        numberOfTrades: Number(account.numberOfTrades ?? account.number_of_trades ?? 0) || 0,
      };

      setTrades(serverTrades);
      setAccountState(nextAccountState);
      setOpenPosition(
        openTrade
          ? buildPositionSnapshot(
              {
                id: openTrade.id,
                symbol: openTrade.symbol,
                side: openTrade.side,
                quantity: openTrade.qty ?? openTrade.quantity,
                entryPrice: openTrade.fill ?? openTrade.entryPrice,
                leverage: openTrade.leverage || 1,
                takeProfit: optionalNumber(openTrade.takeProfit),
                stopLoss: optionalNumber(openTrade.stopLoss),
              },
              fallbackPrice || openTrade.fill
            )
          : null
      );
      if (state.riskManagement) {
        setRiskStatus(state.riskManagement);
        setRiskError("");
      }
      if (state.psychology) {
        applyPsychologyResult(state.psychology);
      }
    },
    [applyPsychologyResult, startingBalance]
  );

  const refreshStoredPsychology = useCallback((options = {}) => {
    if (!user?.id) {
      setPsychologyLoading(false);
      setPsychologyError("");
      return Promise.resolve(null);
    }

    const signature = `latest:${user.id}`;

    if (signature === psychologyPayloadRef.current && !options.force) {
      return Promise.resolve(null);
    }

    psychologyPayloadRef.current = signature;
    const requestId = psychologyRequestIdRef.current + 1;
    psychologyRequestIdRef.current = requestId;

    setPsychologyLoading(true);
    setPsychologyError("");

    return getLatestPsychology(user.id)
      .then((result) => {
        if (requestId !== psychologyRequestIdRef.current) return;

        applyPsychologyResult(result);
      })
      .catch((error) => {
        if (requestId !== psychologyRequestIdRef.current) return;
        const isNoCompletedTrades = String(error.message || "").toLowerCase().includes("filled trade");
        if (options.suppressEmpty && isNoCompletedTrades) {
          setPsychologyError("");
          return;
        }
        if (hasCachedPsychology(user.id)) {
          setPsychologyError("");
          return;
        }
        setPsychologyError(error.message ?? "Psychology prediction failed.");
      })
      .finally(() => {
        if (requestId !== psychologyRequestIdRef.current) return;
        setPsychologyLoading(false);
      });
  }, [applyPsychologyResult, user?.id]);

  useEffect(() => {
    if (!user?.id) return undefined;

    let active = true;

    async function loadAccountSummary() {
      try {
        const summary = await getAccountSummary(user.id, { currentPrice: DEFAULT_BTC_PRICE });
        if (!active || !summary) return;

        setAccountState((prev) => ({
          ...prev,
          initialBalance: Number(summary.initialBalance ?? summary.initial_balance ?? prev.initialBalance) || prev.initialBalance,
          balance: Number(summary.balance ?? prev.balance) || prev.balance,
          currentBalance: Number(summary.currentBalance ?? summary.balance ?? prev.currentBalance) || prev.currentBalance,
          availableBalance: Number(summary.availableBalance ?? summary.available_balance ?? prev.availableBalance) || prev.availableBalance,
          availableMargin: Number(summary.availableMargin ?? summary.available_margin ?? summary.availableBalance ?? prev.availableMargin) || prev.availableMargin,
          usedMargin: Number(summary.usedMargin ?? summary.used_margin ?? prev.usedMargin) || prev.usedMargin,
          equity: Number(summary.equity ?? prev.equity) || prev.equity,
          realizedPnl: Number(summary.realizedPnl ?? summary.realized_pnl ?? prev.realizedPnl) || prev.realizedPnl,
          unrealizedPnl: Number(summary.unrealizedPnl ?? summary.unrealized_pnl ?? prev.unrealizedPnl) || prev.unrealizedPnl,
          totalProfit: Number(summary.totalProfit ?? summary.total_profit ?? prev.totalProfit) || prev.totalProfit,
          totalLoss: Number(summary.totalLoss ?? summary.total_loss ?? prev.totalLoss) || prev.totalLoss,
          winRate: Number(summary.winRate ?? summary.win_rate ?? prev.winRate) || prev.winRate,
          numberOfTrades: Number(summary.numberOfTrades ?? summary.number_of_trades ?? prev.numberOfTrades) || prev.numberOfTrades,
        }));
      } catch (error) {
        console.error("Account Summary Load Error:", error);
      }
    }

    async function loadTradingState() {
      try {
        const state = await getTradingState(user.id, DEFAULT_BTC_PRICE);
        if (!active) return;
        applyTradingState(state, DEFAULT_BTC_PRICE);
        if (!state.psychology) refreshStoredPsychology({ force: true, suppressEmpty: true });
      } catch (error) {
        console.error("Trading State Load Error:", error);
      }
    }

    loadAccountSummary();
    loadTradingState();

    return () => {
      active = false;
    };
  }, [applyTradingState, refreshStoredPsychology, user?.id]);

  useEffect(() => subscribeBTCPrice(setBtcPrice), []);

  useEffect(() => {
    if (openPosition) return;
    refreshRiskStatus();
  }, [openPosition, refreshRiskStatus, psychologyLoadedAt]);

  const hasLivePrice = btcPrice > 0;
  const activePrice = btcPrice || DEFAULT_BTC_PRICE;
  const restoredPositionPrice = Number(openPosition?.entryPrice ?? openPosition?.fill);
  const positionPricingPrice = hasLivePrice
    ? activePrice
    : (Number.isFinite(restoredPositionPrice) && restoredPositionPrice > 0
        ? restoredPositionPrice
        : activePrice);
  const positionWithPnl = useMemo(
    () => buildPositionSnapshot(openPosition, positionPricingPrice),
    [openPosition, positionPricingPrice]
  );

  const completedJournalTrades = useMemo(
    () => trades.filter(isFilledTrade),
    [trades]
  );

  const journalTrades = useMemo(() => {
    return trades.map((trade) => {
      if (String(trade.status || "").toLowerCase() !== "open") {
        return trade;
      }

      const snapshot = buildPositionSnapshot(trade, positionPricingPrice);
      return {
        ...trade,
        ...snapshot,
        pnl: snapshot?.unrealizedPnl ?? trade.pnl,
      };
    });
  }, [trades, positionPricingPrice]);

  const exitPosition = useCallback(
    async ({ tradeId, price, reason = "Manual Exit" }) => {
      if (!openPosition) return { message: "No open position to exit" };
      if (String(openPosition.status || "").toLowerCase() !== "open") {
        return { message: "Position already closed." };
      }
      if (exitInProgressRef.current) return { message: "Exit already in progress." };
      if (!tradeId && openPosition?.id == null) {
        return { message: "Unable to close position: missing trade ID." };
      }

      exitInProgressRef.current = true;
      setExitInProgress(true);
      try {
        const fallbackExitPrice = Number(openPosition.entryPrice ?? openPosition.fill);
        const exitPrice = Number.isFinite(Number(price)) && Number(price) > 0
          ? Number(price)
          : hasLivePrice
          ? activePrice
          : fallbackExitPrice;

        if (!Number.isFinite(exitPrice) || exitPrice <= 0) {
          return { message: "Unable to close position with an invalid price." };
        }
        const state = await closeBackendTrade(user?.id, {
          tradeId: tradeId ?? String(openPosition.id),
          price: exitPrice,
          reason,
        });
        applyTradingState(state, exitPrice);
        const realized = Number(state?.trade?.pnl ?? 0);

        return {
          message: `Position closed @ ${exitPrice.toFixed(2)} | PnL ${realized >= 0 ? "+" : ""}${realized.toFixed(2)}`,
        };
      } catch (error) {
        const message = typeof error?.message === "string" ? error.message : "Failed to close position.";
        const normalized = String(message).toLowerCase();

        if (user?.id && normalized.includes("already closed")) {
          try {
            const refreshed = await getTradingState(user.id, activePrice);
            applyTradingState(refreshed, activePrice);
          } catch (refreshError) {
            console.warn("Failed to refresh state after closed trade error:", refreshError);
          }
        }

        return { message };
      } finally {
        exitInProgressRef.current = false;
        setExitInProgress(false);
      }
    },
    [activePrice, applyTradingState, hasLivePrice, openPosition, user?.id]
  );

  async function placeOrder(order) {
    if (openPosition) {
      return { message: "Close the open position before placing another trade" };
    }

    const orderPreview = buildOrderPreview({
      side: order.side,
      price: order.price,
      quantity: order.quantity,
      leverage: order.leverage,
    });
    const requiredMargin = orderPreview.marginUsed;
    if (requiredMargin > availableBalanceForOrder) {
      return { message: "Insufficient available margin" };
    }

    const state = await openBackendTrade(user?.id, {
      ...order,
      accountBalance: Number(accountState.currentBalance ?? accountState.balance ?? startingBalance) || startingBalance,
    });
    applyTradingState(state, order.price);
    const executed = state?.trade || order;

    return {
      message: `${executed.side === "buy" ? "Buy" : "Sell"} position opened @ ${Number(executed.fill ?? order.price).toFixed(2)}`,
    };
  }

  async function updatePositionRisk({ takeProfit, stopLoss }) {
    if (!openPosition) return { message: "No open position to update" };

    const state = await updateBackendTradeProtection(user?.id, {
      tradeId: openPosition.id,
      takeProfit,
      stopLoss,
      currentPrice: activePrice,
    });
    applyTradingState(state, activePrice);
    return { message: "Take profit / stop loss updated" };
  }

  const startVerticalResize = useCallback((event) => {
    event.preventDefault();

    const terminal = terminalRef.current;
    if (!terminal) return;

    const handle = event.currentTarget;
    const pointerId = event.pointerId;
    const minTopPx = 260;
    const minJournalPx = 170;
    const handlePx = 8;
    let rafId = null;
    let lastClientY = event.clientY;
    const previousCursor = document.body.style.cursor;
    const previousUserSelect = document.body.style.userSelect;

    if (handle.setPointerCapture) {
      handle.setPointerCapture(pointerId);
    }

    function resizeTo(clientY) {
      const bounds = terminal.getBoundingClientRect();
      const nextTopPx = clientY - bounds.top;
      const maxTopPx = bounds.height - minJournalPx - handlePx;
      const clampedTopPx = Math.min(Math.max(nextTopPx, minTopPx), maxTopPx);
      setTopHeightPct((clampedTopPx / bounds.height) * 100);
    }

    function scheduleResize(clientY) {
      lastClientY = clientY;
      if (rafId) return;
      rafId = requestAnimationFrame(() => {
        rafId = null;
        resizeTo(lastClientY);
      });
    }

    function handlePointerMove(moveEvent) {
      moveEvent.preventDefault();
      scheduleResize(moveEvent.clientY);
    }

    function stopResize() {
      if (rafId) cancelAnimationFrame(rafId);
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", stopResize);
      window.removeEventListener("pointercancel", stopResize);
      if (handle.releasePointerCapture && handle.hasPointerCapture?.(pointerId)) {
        handle.releasePointerCapture(pointerId);
      }
      document.body.style.cursor = previousCursor;
      document.body.style.userSelect = previousUserSelect;
    }

    document.body.style.cursor = "row-resize";
    document.body.style.userSelect = "none";
    scheduleResize(event.clientY);
    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", stopResize);
    window.addEventListener("pointercancel", stopResize);
  }, []);

  function handleLogout() {
    logout();
    navigate("/", { replace: true });
  }

  return (
    <div
      ref={terminalRef}
      className="terminal-shell"
    >
      <header className="terminal-account-bar">
        <div className="terminal-account-metrics" aria-label="Trading account balances">
          <div className="terminal-account-metric">
            <span>Account Balance</span>
            <strong>{formatUsd(accountBalance)}</strong>
          </div>
          <div className="terminal-account-metric">
            <span>Available Balance</span>
            <strong>{formatUsd(availableMargin)}</strong>
          </div>
          <div className="terminal-account-metric">
            <span>Equity</span>
            <strong>{formatUsd(equity)}</strong>
          </div>
        </div>
        <div className="terminal-user-actions">
          <span>{user?.username || "Trader"}</span>
          <button className="terminal-logout" type="button" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </header>

      {/* Top Section */}
      <div
        className="terminal-workspace"
        style={{
          flexBasis: `${topHeightPct}%`,
        }}
      >
        {/* Trading Chart */}
        <div className="terminal-chart-pane">
          <TradingViewChart
            symbol="BINANCE:BTCUSDT"
            interval="1"
          />
        </div>

        {/* Order Panel */}
        <div className="terminal-order-pane">
          <OrderPanel
            btcPrice={activePrice}
            availableBalance={availableMargin}
            openPosition={positionWithPnl}
            marketPriceReady={hasLivePrice}
            riskStatus={riskStatus}
            riskLoading={riskLoading}
            riskError={riskError}
            onBuy={placeOrder}
            onSell={placeOrder}
            onExit={exitPosition}
            onUpdateRisk={updatePositionRisk}
            exitInProgress={exitInProgress}
          />
        </div>
      </div>

      <div
        className="terminal-resizer"
        onPointerDown={startVerticalResize}
        role="separator"
        aria-orientation="horizontal"
        aria-label="Resize trading journal"
      >
        <div />
      </div>

      {/* Trading Journal */}
      <div className="terminal-bottom-pane">
        <div className="terminal-bottom-tabs">
          {[
            ["journal", "Trade Journal"],
            ["psychology", "Trader Psychology"],
            ["reports", "Reports"],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={bottomPanel === key ? "active" : ""}
              onClick={() => setBottomPanel(key)}
            >
              {label}
            </button>
          ))}
        </div>

        {bottomPanel === "journal" ? (
          <TradingJournal
            trades={journalTrades}
            accountBalance={accountBalance}
            equity={equity}
            realizedPnl={Number(accountState.realizedPnl ?? 0) || 0}
            unrealizedPnl={unrealizedPnl}
            accountMargin={accountMargin}
            availableMargin={availableMargin}
            ordersMargin={accountMargin}
          />
        ) : bottomPanel === "psychology" ? (
          <TraderPsychology
            trades={trades}
            prediction={psychologyPrediction}
            changes={psychologyChanges}
            completedCount={completedJournalTrades.length}
            lastUpdated={psychologyLoadedAt}
            loading={psychologyLoading}
            error={psychologyError}
            riskStatus={riskStatus}
            riskLoading={riskLoading}
            riskError={riskError}
          />
        ) : (
          <Reports />
        )}
      </div>
    </div>
  );
}

export default TradingTerminal;
