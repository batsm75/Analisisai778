import React, { useEffect, useRef, memo } from "react";

function EconomicCalendar({ height = 560, importance = "-1,0,1" }) {
  const container = useRef(null);

  useEffect(() => {
    if (!container.current) return;
    container.current.innerHTML = "";
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-events.js";
    script.async = true;
    script.type = "text/javascript";
    script.onerror = () => { /* swallow cross-origin script errors */ };
    script.innerHTML = JSON.stringify({
      colorTheme: "dark",
      isTransparent: false,
      width: "100%",
      height: String(height),
      locale: "id",
      importanceFilter: importance,
      currencyFilter: "USD,EUR,GBP,JPY,CNY,CAD,AUD,NZD,CHF",
      backgroundColor: "#0a0a0a",
    });
    container.current.appendChild(script);
  }, [height, importance]);

  return (
    <div className="tradingview-widget-container" ref={container} style={{ height, width: "100%" }} data-testid="tv-calendar" />
  );
}

export default memo(EconomicCalendar);
