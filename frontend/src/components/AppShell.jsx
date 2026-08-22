import React from "react";
import Sidebar from "@/components/Sidebar";
import TickerBar from "@/components/TickerBar";
import BottomNav from "@/components/BottomNav";
import MobileUserMenu from "@/components/MobileUserMenu";
import { Terminal } from "lucide-react";
import { Link } from "react-router-dom";

export default function AppShell({ children, title, subtitle, right }) {
  return (
    <div className="h-screen w-screen overflow-hidden bg-[#050505] flex">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <TickerBar />
        <div className="h-12 border-b border-[#222] bg-[#0A0A0A] flex items-center justify-between px-4 md:px-6 gap-3">
          <Link to="/dashboard" className="md:hidden flex items-center gap-2 shrink-0" data-testid="mobile-brand">
            <Terminal className="w-4 h-4 text-[#FFB000]" strokeWidth={1.5} />
            <span className="font-mono text-[10px] tracking-[0.2em] text-[#FFB000]">APEXQUANT</span>
          </Link>
          <div className="hidden md:block min-w-0">
            <div className="font-mono text-[10px] text-zinc-500 tracking-widest uppercase truncate">{subtitle || "TERMINAL"}</div>
            <div className="text-sm font-bold tracking-tight text-zinc-100 truncate">{title}</div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            {right}
            <MobileUserMenu />
          </div>
        </div>
        <div className="md:hidden px-4 pt-2 pb-1 border-b border-[#222] bg-[#0A0A0A]">
          <div className="font-mono text-[9px] text-zinc-500 tracking-widest uppercase truncate">{subtitle || "TERMINAL"}</div>
          <div className="text-sm font-bold tracking-tight text-zinc-100 truncate">{title}</div>
        </div>
        <div className="flex-1 overflow-y-auto p-3 md:p-4 bg-[#050505] pb-20 md:pb-4">
          {children}
        </div>
        <div className="hidden md:flex border-t border-[#222] bg-[#050505] px-6 py-2 text-[10px] font-mono text-zinc-600 items-center justify-between">
          <span>APEXQUANT ELITE • ANALYSIS ONLY • NOT FINANCIAL ADVICE</span>
          <span>SYSTEM STATUS: <span className="text-[#00FF41]">ONLINE</span></span>
        </div>
        <BottomNav />
      </div>
    </div>
  );
}
