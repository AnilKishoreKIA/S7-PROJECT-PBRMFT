import { useMemo } from "react";

function buildEmbedUrl(symbol, interval) {
  const params = new URLSearchParams({
    symbol,
    interval,
    theme: "dark",
    style: "1",
    timezone: "Etc/UTC",
    withdateranges: "1",
    hide_side_toolbar: "0",
    hide_top_toolbar: "0",
    allow_symbol_change: "0",
    saveimage: "0",
    calendar: "0",
    locale: "en",
    utm_source: typeof window !== "undefined" ? window.location.host : "localhost",
    utm_medium: "widget",
    utm_campaign: "chart",
  });

  return `https://www.tradingview.com/widgetembed/?${params.toString()}`;
}

export default function TradingViewChart({
  symbol = "BINANCE:BTCUSDT",
  interval = "1",
}) {
  const chartLabel = useMemo(() => `${symbol} (${interval})`, [interval, symbol]);
  const embedUrl = useMemo(() => buildEmbedUrl(symbol, interval), [symbol, interval]);

  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        height: "100%",
        minHeight: "320px",
        minWidth: "320px",
        overflow: "hidden",
        background: "#131722",
        borderRadius: "10px",
        border: "1px solid #2a2e39",
        boxShadow: "inset 0 0 0 1px rgba(255,255,255,0.02)",
      }}
    >
      <iframe
        key={embedUrl}
        src={embedUrl}
        title={`TradingView chart for ${chartLabel}`}
        style={{
          width: "100%",
          height: "100%",
          minHeight: "300px",
          border: "none",
          display: "block",
          background: "#131722",
        }}
        allow="fullscreen"
        loading="lazy"
        referrerPolicy="no-referrer-when-downgrade"
        aria-label={`TradingView chart for ${chartLabel}`}
      />
    </div>
  );
}
