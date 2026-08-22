import React from "react";
import Sidebar from "@/components/Sidebar";
import TickerBar from "@/components/TickerBar";

export default function AppShell({ children, title, subtitle, right }) {
  return (
    <div className="h-screen w-screen overflow-hidden bg-[#050505] flex">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <TickerBar />
        <div className="h-12 border-b border-[#222] bg-[#0A0A0A] flex items-center justify-between px-6">
          <div>
            <div className="font-mono text-[10px] text-zinc-500 tracking-widest uppercase">{subtitle || "TERMINAL"}</div>
            <div className="text-sm font-bold tracking-tight text-zinc-100">{title}</div>
          </div>
          <div className="flex items-center gap-3">{right}</div>
        </div>
        <div className="flex-1 overflow-y-auto p-4 bg-[#050505]">
          {children}
        </div>
        <div className="border-t border-[#222] bg-[#050505] px-6 py-2 text-[10px] font-mono text-zinc-600 flex items-center justify-between">
          <span>APEXQUANT ELITE • ANALYSIS ONLY • NOT FINANCIAL ADVICE</span>
          <span>SYSTEM STATUS: <span className="text-[#00FF41]">ONLINE</span></span>
        </div>
      </div>
    </div>
  );
}
