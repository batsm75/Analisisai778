import React from "react";
import { NavLink } from "react-router-dom";
import { Radar, LineChart, MessageSquare, History, Settings as SettingsIcon } from "lucide-react";

const items = [
  { to: "/dashboard", label: "INSIDER", icon: Radar, testid: "bottom-nav-dashboard" },
  { to: "/analyze", label: "SETUP", icon: LineChart, testid: "bottom-nav-analyze" },
  { to: "/prediction", label: "PREDICT", icon: MessageSquare, testid: "bottom-nav-prediction" },
  { to: "/history", label: "HISTORY", icon: History, testid: "bottom-nav-history" },
  { to: "/settings", label: "SETUP", icon: SettingsIcon, testid: "bottom-nav-settings" },
];

export default function BottomNav() {
  return (
    <nav
      data-testid="bottom-nav"
      className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-[#0A0A0A] border-t border-[#222] grid grid-cols-5"
      style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
    >
      {items.map((it, idx) => (
        <NavLink
          key={it.to}
          to={it.to}
          data-testid={it.testid}
          className={({ isActive }) =>
            `flex flex-col items-center justify-center gap-0.5 py-2 border-t-2 transition-colors ${
              isActive
                ? "border-t-[#FFB000] text-[#FFB000] bg-[#111]"
                : "border-t-transparent text-zinc-500 hover:text-zinc-200"
            } ${idx > 0 ? "border-l border-l-[#222]" : ""}`
          }
        >
          <it.icon className="w-4 h-4" strokeWidth={1.75} />
          <span className="font-mono text-[9px] tracking-widest">{idx === 4 ? "CONFIG" : it.label}</span>
        </NavLink>
      ))}
    </nav>
  );
}
