import React, { memo, useEffect, useRef } from "react";
import { BarChart3, CalendarDays } from "lucide-react";

export const TVChart = memo(function TVChart({ symbol, market }) {
  const ref = useRef(null);
  useEffect(() => {
    const tvSymbol =
      market === "FUTURES"
        ? `BINANCE:${(symbol || "BTCUSDT").replace("/", "")}`
        : `OANDA:${(symbol || "XAU/USD").replace("/", "")}`;
    const container = ref.current;
    if (!container) return;
    container.innerHTML = "";
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
    script.async = true;
    script.innerHTML = JSON.stringify({
      autosize: true,
      symbol: tvSymbol,
      interval: "15",
      timezone: "Asia/Jakarta",
      theme: "dark",
      style: "1",
      locale: "id",
      backgroundColor: "#0e1013",
      gridColor: "rgba(255,255,255,0.04)",
      hide_top_toolbar: false,
      allow_symbol_change: true,
      support_host: "https://www.tradingview.com",
    });
    container.appendChild(script);
  }, [symbol, market]);

  return (
    <div className="panel" data-testid="tv-chart">
      <div className="px-4 py-2.5 border-b border-term-line flex items-center gap-2">
        <BarChart3 className="w-3.5 h-3.5 text-term-amber" />
        <span className="label">CANDLESTICK INTERAKTIF</span>
      </div>
      <div className="h-[420px]" ref={ref} />
    </div>
  );
});

export const TVCalendar = memo(function TVCalendar() {
  const ref = useRef(null);
  useEffect(() => {
    const container = ref.current;
    if (!container) return;
    container.innerHTML = "";
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-events.js";
    script.async = true;
    script.innerHTML = JSON.stringify({
      colorTheme: "dark",
      isTransparent: true,
      width: "100%",
      height: 560,
      locale: "id",
      importanceFilter: "0,1",
      currencyFilter: "USD,EUR,GBP,JPY,AUD,CAD,CHF,NZD",
    });
    container.appendChild(script);
  }, []);

  return (
    <div className="panel" data-testid="tv-calendar">
      <div className="px-4 py-2.5 border-b border-term-line flex items-center gap-2">
        <CalendarDays className="w-3.5 h-3.5 text-term-amber" />
        <span className="label">KALENDER EKONOMI</span>
      </div>
      <div ref={ref} />
    </div>
  );
});
