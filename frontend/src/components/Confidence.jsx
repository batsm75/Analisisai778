import React from "react";

export default function Confidence({ value, className = "" }) {
  const pct = Math.max(0, Math.min(100, value || 0));
  const color = pct >= 75 ? "#00FF41" : pct >= 50 ? "#FFB000" : "#FF003C";
  return (
    <div className={`flex items-center gap-2 ${className}`}>
      <div className="flex-1 h-1.5 bg-[#0A0A0A] border border-[#222] relative overflow-hidden min-w-[60px]">
        <div className="h-full transition-all duration-300" style={{ width: `${pct}%`, background: color }} />
      </div>
      <span className="font-mono text-[11px] tabular text-zinc-200 min-w-[32px] text-right">{pct}%</span>
    </div>
  );
}
