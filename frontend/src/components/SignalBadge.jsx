import React from "react";

const styles = {
  BUY: "text-[#00FF41] border-[#00FF41] bg-[#00FF41]/10",
  SELL: "text-[#FF003C] border-[#FF003C] bg-[#FF003C]/10",
  NEUTRAL: "text-zinc-400 border-zinc-600 bg-zinc-600/10",
  BULLISH: "text-[#00FF41] border-[#00FF41] bg-[#00FF41]/10",
  BEARISH: "text-[#FF003C] border-[#FF003C] bg-[#FF003C]/10",
  Win: "text-[#00FF41] border-[#00FF41] bg-[#00FF41]/10",
  Loss: "text-[#FF003C] border-[#FF003C] bg-[#FF003C]/10",
  BreakEven: "text-[#FFB000] border-[#FFB000] bg-[#FFB000]/10",
  Pending: "text-zinc-400 border-zinc-600 bg-zinc-800/40",
};

export default function SignalBadge({ signal, className = "", size = "sm", testId }) {
  const s = styles[signal] || styles.NEUTRAL;
  const sz = size === "lg" ? "text-sm px-3 py-1" : size === "md" ? "text-xs px-2.5 py-0.5" : "text-[10px] px-1.5 py-0.5";
  return (
    <span
      data-testid={testId}
      className={`inline-flex items-center border font-mono font-bold uppercase tracking-widest ${s} ${sz} ${className}`}
    >
      {signal}
    </span>
  );
}
