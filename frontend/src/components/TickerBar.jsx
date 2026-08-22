import React, { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function TickerBar() {
  const [items, setItems] = useState([]);

  useEffect(() => {
    let mounted = true;
    const load = async () => {
      try {
        const r = await api.get("/market/ticker-strip");
        if (mounted) setItems(r.data.items || []);
      } catch {}
    };
    load();
    const id = setInterval(load, 60000);
    return () => { mounted = false; clearInterval(id); };
  }, []);

  if (!items.length) {
    return (
      <div className="h-9 border-b border-[#222] bg-[#0A0A0A] flex items-center px-4 text-[10px] font-mono text-zinc-600 tracking-widest">
        <span className="cursor-blink">LOADING FEED</span>
      </div>
    );
  }

  const line = (
    <div className="inline-flex items-center gap-8 px-4">
      {items.map((it, idx) => (
        <span key={idx} className="inline-flex items-center gap-2 font-mono text-[11px]">
          <span className="text-zinc-500">{it.pair}</span>
          <span className="text-zinc-100">{Number(it.price).toLocaleString(undefined, { maximumFractionDigits: 5 })}</span>
          <span className={it.change_pct >= 0 ? "text-[#00FF41]" : "text-[#FF003C]"}>
            {it.change_pct >= 0 ? "+" : ""}{Number(it.change_pct).toFixed(2)}%
          </span>
          <span className="text-zinc-700">•</span>
        </span>
      ))}
    </div>
  );

  return (
    <div className="h-9 border-b border-[#222] bg-[#0A0A0A] overflow-hidden relative" data-testid="ticker-bar">
      <div className="marquee-track">
        {line}{line}
      </div>
    </div>
  );
}
