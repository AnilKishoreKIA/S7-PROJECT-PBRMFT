import { useState, useMemo } from "react";
import { Search, ChevronDown, Download, ListFilter } from "lucide-react";

const STYLES = `
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

  * { box-sizing: border-box; margin: 0; padding: 0; }

  .tj-root {
    width: 100%; background: #0b0f1a; color: #ffffff; font-family: 'Inter', sans-serif;
    padding: 16px; display: flex; flex-direction: column; gap: 16px; border-radius: 12px;
  }

  .tj-stats { display: grid; grid-template-columns: repeat(7, 1fr); gap: 0; background: #141820; border-radius: 12px; padding: 14px 20px; }
  .tj-stat { display: flex; flex-direction: column; gap: 6px; padding: 0 14px; border-right: 1px solid #22283a; }
  .tj-stat:last-child { border-right: none; }
  .tj-stat-label { display: flex; align-items: center; gap: 5px; font-size: 12px; color: #9aa0b0; font-weight: 500; white-space: nowrap; }
  .tj-help {
    width: 13px; height: 13px; border-radius: 50%; background: #22283a; color: #6b7280;
    font-size: 9px; font-weight: 700; display: inline-flex; align-items: center;
    justify-content: center; flex-shrink: 0; cursor: default;
  }
  .tj-stat-val { font-family: 'JetBrains Mono', monospace; font-size: 16px; font-weight: 600; color: #e8eaf0; letter-spacing: -0.2px; }
  .tj-stat-val.pos { color: #22c55e; }
  .tj-stat-val.neg { color: #ff3d3d; }

  .tj-download {
    position: absolute; top: 16px; right: 16px; width: 34px; height: 34px; border-radius: 8px;
    background: #141820; border: 1px solid #22283a; color: #9aa0b0; display: flex;
    align-items: center; justify-content: center; cursor: pointer; transition: border-color 0.15s, color 0.15s;
  }
  .tj-download:hover { border-color: #384060; color: #e8eaf0; }

  .tj-filter-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  .tj-tabs { display: flex; gap: 8px; }
  .tj-tab {
    display: flex; align-items: center; gap: 7px; padding: 8px 14px; border-radius: 8px;
    border: 1px solid #22283a; background: transparent; color: #9aa0b0; font-size: 13px;
    font-weight: 500; cursor: pointer; font-family: 'Inter', sans-serif;
    transition: border-color 0.15s, color 0.15s, background 0.15s;
  }
  .tj-tab:hover:not(.active) { border-color: #384060; color: #c8ccd8; }
  .tj-tab.active { border-color: #e8eaf0; color: #ffffff; background: #141820; }
  .tj-tab-count { background: #22283a; padding: 1px 7px; border-radius: 6px; font-size: 11px; font-weight: 600; color: #c8ccd8; }
  .tj-tab.active .tj-tab-count { background: #2455ff; color: #ffffff; }

  .tj-right-controls { display: flex; align-items: center; gap: 10px; }
  .tj-search { display: flex; align-items: center; gap: 8px; background: #141820; border: 1px solid #22283a; border-radius: 8px; padding: 8px 12px; width: 220px; }
  .tj-search input { background: transparent; border: none; outline: none; color: #e8eaf0; font-size: 13px; font-family: 'Inter', sans-serif; width: 100%; }
  .tj-search input::placeholder { color: #6b7280; }
  .tj-search svg { color: #6b7280; flex-shrink: 0; }

  .tj-icon-btn {
    width: 34px; height: 34px; border-radius: 8px; background: #141820; border: 1px solid #22283a;
    color: #9aa0b0; display: flex; align-items: center; justify-content: center; cursor: pointer;
    transition: border-color 0.15s, color 0.15s; flex-shrink: 0;
  }
  .tj-icon-btn:hover { border-color: #384060; color: #e8eaf0; }

  .tj-table-wrap { background: #0b0f1a; border-radius: 12px; overflow-x: auto; }
  .tj-table { width: 100%; border-collapse: collapse; min-width: 1120px; }
  .tj-table thead th {
    text-align: left; font-size: 12px; font-weight: 600; color: #6b7280; padding: 10px 14px;
    border-bottom: 1px solid #1a1f2e; white-space: nowrap; cursor: pointer; user-select: none;
  }
  .tj-table thead th .tj-sort { display: inline-flex; align-items: center; gap: 4px; }
  .tj-table thead th:hover { color: #c8ccd8; }
  .tj-table tbody td { padding: 13px 14px; font-size: 13px; color: #c8ccd8; border-bottom: 1px solid #141820; white-space: nowrap; font-family: 'JetBrains Mono', monospace; }
  .tj-table tbody tr:hover { background: #10141f; }

  .tj-sym-cell { display: flex; align-items: center; gap: 8px; font-family: 'Inter', sans-serif; font-weight: 600; color: #e8eaf0; }
  .tj-sym-dot { width: 6px; height: 6px; border-radius: 50%; background: #2455ff; flex-shrink: 0; }

  .tj-side-pill { display: inline-flex; padding: 3px 9px; border-radius: 6px; font-size: 12px; font-weight: 600; font-family: 'Inter', sans-serif; }
  .tj-side-pill.buy { color: #4d8aff; background: rgba(77,138,255,0.12); }
  .tj-side-pill.sell { color: #ff3d3d; background: rgba(255,61,61,0.12); }

  .tj-status-pill { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; font-family: 'Inter', sans-serif; }
  .tj-status-dot { width: 6px; height: 6px; border-radius: 50%; }
  .tj-status-pill.filled .tj-status-dot { background: #22c55e; }
  .tj-status-pill.filled { color: #22c55e; }
  .tj-status-pill.open .tj-status-dot { background: #4d8aff; }
  .tj-status-pill.open { color: #4d8aff; }
  .tj-status-pill.cancelled .tj-status-dot { background: #9aa0b0; }
  .tj-status-pill.cancelled { color: #9aa0b0; }
  .tj-status-pill.rejected .tj-status-dot { background: #ff3d3d; }
  .tj-status-pill.rejected { color: #ff3d3d; }

  .tj-empty { text-align: center; padding: 48px 20px; color: #6b7280; font-size: 13px; font-family: 'Inter', sans-serif; }
  .tj-oid { color: #6b7280; font-size: 12px; }
  .tj-pnl.pos { color: #22c55e; }
  .tj-pnl.neg { color: #ff3d3d; }
  .tj-container { position: relative; }

  @media (max-width: 720px) {
    .tj-stats { grid-template-columns: repeat(3, 1fr); row-gap: 14px; }
    .tj-stat { border-right: none; }
    .tj-filter-row { flex-direction: column; align-items: stretch; }
    .tj-right-controls { justify-content: space-between; }
    .tj-search { width: 100%; }
  }
`;

const STATUS_TABS = [
  { key: "all", label: "All" },
  { key: "open", label: "Open" },
  { key: "filled", label: "Filled" },
  { key: "cancelled", label: "Cancelled" },
  { key: "rejected", label: "Rejected" },
];

function fmtUSD(n) {
  return n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtBTC(n) {
  return n.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 8 });
}

/**
 * TradeJournal — pure display component, no demo data.
 * Feed it real trades from a parent that owns the trading state.
 *
 * trades row shape: { id, symbol, side, qty, leverage, takeProfit, stopLoss, fill, status, pnl, placed, closed }
 * status: "open" | "filled" | "cancelled" | "rejected"
 */
export default function TradeJournal({
  trades = [],
  accountBalance = 100000,
  equity = 100000,
  realizedPnl = 0,
  unrealizedPnl = 0,
  accountMargin = 0,
  availableMargin = 100000,
  ordersMargin = 0,
}) {
  const [activeTab, setActiveTab] = useState("all");
  const [query, setQuery] = useState("");
  const [sortKey, setSortKey] = useState("id");
  const [sortDir, setSortDir] = useState("desc");

  const marginLevel = accountMargin > 0 ? (equity / accountMargin) * 100 : 100;

  const counts = useMemo(() => {
    const c = { all: trades.length, open: 0, filled: 0, cancelled: 0, rejected: 0 };
    trades.forEach((t) => { c[t.status] = (c[t.status] || 0) + 1; });
    return c;
  }, [trades]);

  const filtered = useMemo(() => {
    let rows = trades;
    if (activeTab !== "all") rows = rows.filter((t) => t.status === activeTab);
    if (query.trim()) {
      const q = query.trim().toLowerCase();
      rows = rows.filter((t) => t.id.toLowerCase().includes(q) || t.symbol.toLowerCase().includes(q));
    }
    const dir = sortDir === "asc" ? 1 : -1;
    rows = [...rows].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      if (sortKey === "id") {
        const aid = Number.parseInt(String(av ?? "").replace(/\D/g, ""), 10);
        const bid = Number.parseInt(String(bv ?? "").replace(/\D/g, ""), 10);
        if (Number.isFinite(aid) && Number.isFinite(bid)) return (aid - bid) * dir;
      }
      if (typeof av === "number" && typeof bv === "number") return (av - bv) * dir;
      return String(av).localeCompare(String(bv)) * dir;
    });
    return rows;
  }, [trades, activeTab, query, sortKey, sortDir]);

  function toggleSort(key) {
    if (sortKey === key) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortKey(key); setSortDir("desc"); }
  }

  function handleExport() {
    const header = ["Order ID", "Symbol", "Side", "Quantity", "Leverage", "Take profit", "Stop loss", "Fill price", "Status", "PnL", "Placing time", "Closing time"];
    const rows = filtered.map((t) => [t.id, t.symbol, t.side, t.qty, t.leverage, t.takeProfit, t.stopLoss, t.fill, t.status, t.pnl, t.placed, t.closed]);
    const csv = [header, ...rows].map((r) => r.join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "trade_journal.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  const stats = [
    { label: "Account Balance", val: fmtUSD(accountBalance), tone: "" },
    { label: "Equity", val: fmtUSD(equity), tone: "" },
    { label: "Realized PnL", val: `${realizedPnl >= 0 ? "+" : ""}${fmtUSD(realizedPnl)}`, tone: realizedPnl > 0 ? "pos" : realizedPnl < 0 ? "neg" : "" },
    { label: "Unrealized PnL", val: `${unrealizedPnl >= 0 ? "+" : ""}${fmtUSD(unrealizedPnl)}`, tone: unrealizedPnl > 0 ? "pos" : unrealizedPnl < 0 ? "neg" : "" },
    { label: "Account Margin", val: fmtUSD(accountMargin), tone: "" },
    { label: "Available Margin", val: fmtUSD(availableMargin), tone: "" },
    { label: "Orders Margin", val: fmtUSD(ordersMargin), tone: "" },
    { label: "Margin Level", val: `${marginLevel.toFixed(2)}%`, tone: "" },
  ];

  function renderSortHead(label, colKey) {
    return (
      <th key={colKey} onClick={() => toggleSort(colKey)}>
        <span className="tj-sort">
          {label}
          <ChevronDown
            size={12}
            style={{
              opacity: sortKey === colKey ? 1 : 0.35,
              transform: sortKey === colKey && sortDir === "asc" ? "rotate(180deg)" : "none",
              transition: "transform 0.15s",
            }}
          />
        </span>
      </th>
    );
  }

  return (
    <>
      <style>{STYLES}</style>
      <div className="tj-root">
        <div className="tj-container">
          <div className="tj-stats">
            {stats.map((s) => (
              <div className="tj-stat" key={s.label}>
                <div className="tj-stat-label">{s.label}<span className="tj-help">?</span></div>
                <div className={`tj-stat-val ${s.tone}`}>{s.val}</div>
              </div>
            ))}
          </div>
          <div className="tj-download" onClick={handleExport} title="Export CSV">
            <Download size={15} />
          </div>
        </div>

        <div className="tj-filter-row">
          <div className="tj-tabs">
            {STATUS_TABS.map((t) => (
              <button key={t.key} className={`tj-tab ${activeTab === t.key ? "active" : ""}`} onClick={() => setActiveTab(t.key)}>
                {t.label}
                <span className="tj-tab-count">{counts[t.key] || 0}</span>
              </button>
            ))}
          </div>

          <div className="tj-right-controls">
            <div className="tj-search">
              <Search size={14} />
              <input placeholder="Search by Order ID" value={query} onChange={(e) => setQuery(e.target.value)} />
            </div>
            <div className="tj-icon-btn" title="Filters"><ListFilter size={15} /></div>
          </div>
        </div>

        <div className="tj-table-wrap">
          <table className="tj-table">
            <thead>
              <tr>
                {renderSortHead("Symbol", "symbol")}
                {renderSortHead("Side", "side")}
                {renderSortHead("Quantity", "qty")}
                {renderSortHead("Leverage", "leverage")}
                {renderSortHead("Take profit", "takeProfit")}
                {renderSortHead("Stop loss", "stopLoss")}
                {renderSortHead("RR", "riskRewardRatio")}
                {renderSortHead("Fill price", "fill")}
                {renderSortHead("Status", "status")}
                {renderSortHead("PnL", "pnl")}
                {renderSortHead("Placing time", "placed")}
                {renderSortHead("Closing time", "closed")}
                <th>Order ID</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 && (
                <tr><td colSpan={13} className="tj-empty">No trades yet - orders you place will show up here.</td></tr>
              )}
              {filtered.map((t) => (
                <tr key={t.id}>
                  <td><div className="tj-sym-cell"><span className="tj-sym-dot" />{t.symbol}</div></td>
                  <td><span className={`tj-side-pill ${t.side}`}>{t.side === "buy" ? "Buy" : "Sell"}</span></td>
                  <td>{typeof t.qty === "number" ? fmtBTC(t.qty) : t.qty}</td>
                  <td>{t.leverage ? `${t.leverage}x` : "1x"}</td>
                  <td>{typeof t.takeProfit === "number" ? fmtUSD(t.takeProfit) : t.takeProfit}</td>
                  <td>{typeof t.stopLoss === "number" ? fmtUSD(t.stopLoss) : t.stopLoss}</td>
                  <td>{typeof t.riskRewardRatio === "number" ? `1:${t.riskRewardRatio.toFixed(2)}` : t.riskRewardRatio ?? "—"}</td>
                  <td>{typeof t.fill === "number" ? fmtUSD(t.fill) : t.fill}</td>
                  <td>
                    <span className={`tj-status-pill ${t.status}`}>
                      <span className="tj-status-dot" />
                      {t.status.charAt(0).toUpperCase() + t.status.slice(1)}
                    </span>
                  </td>
                  <td className={`tj-pnl ${t.pnl > 0 ? "pos" : t.pnl < 0 ? "neg" : ""}`}>
                    {typeof t.pnl === "number" ? `${t.pnl >= 0 ? "+" : ""}${fmtUSD(t.pnl)}` : "-"}
                  </td>
                  <td>{t.placed}</td>
                  <td>{t.closed}</td>
                  <td className="tj-oid">{t.id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
