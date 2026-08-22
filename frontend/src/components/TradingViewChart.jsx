import React, { useEffect, useRef, memo } from "react";

const TV_SYMBOL_MAP = {
  // FX
  "EUR/USD": "OANDA:EURUSD",
  "GBP/USD": "OANDA:GBPUSD",
  "USD/JPY": "OANDA:USDJPY",
  "AUD/USD": "OANDA:AUDUSD",
  "USD/CAD": "OANDA:USDCAD",
  "NZD/USD": "OANDA:NZDUSD",
  "USD/CHF": "OANDA:USDCHF",
  "XAU/USD": "OANDA:XAUUSD",
  "EUR/JPY": "OANDA:EURJPY",
  "GBP/JPY": "OANDA:GBPJPY",
  "AUD/JPY": "OANDA:AUDJPY",
};

function mapSymbol(market, pair) {
  if (market === "fx") return TV_SYMBOL_MAP[pair] || `FX:${pair.replace("/", "")}`;
  // crypto: BINANCE perpetual
  const clean = pair.replace("/", "");
  return `BINANCE:${clean}.P`;
}

function TradingViewChart({ market = "crypto", pair = "BTCUSDT", interval = "60", height = 480 }) {
  const container = useRef(null);
  const symbol = mapSymbol(market, pair);

  useEffect(() => {
    if (!container.current) return;
    // clear
    container.current.innerHTML = "";
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
    script.async = true;
    script.type = "text/javascript";
    script.onerror = () => { /* swallow cross-origin script errors */ };
    script.innerHTML = JSON.stringify({
      symbol,
      interval,
      timezone: "Etc/UTC",
      theme: "dark",
      style: "1",
      locale: "en",
      backgroundColor: "#0a0a0a",
      gridColor: "rgba(255, 176, 0, 0.06)",
      hide_top_toolbar: false,
      hide_legend: false,
      allow_symbol_change: false,
      save_image: false,
      support_host: "https://www.tradingview.com",
      width: "100%",
      height: String(height),
      calendar: false,
      studies: ["STD;EMA", "STD;RSI"],
    });
    container.current.appendChild(script);
  }, [symbol, interval, height]);

  return (
    <div className="tradingview-widget-container" ref={container} style={{ height, width: "100%" }} data-testid="tv-chart" />
  );
}

export default memo(TradingViewChart);
