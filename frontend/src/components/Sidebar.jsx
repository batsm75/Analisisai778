import React from "react";
import { NavLink, Link } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { Activity, Radar, LineChart, MessageSquare, History, Settings as SettingsIcon, LogOut, Terminal } from "lucide-react";

const items = [
  { to: "/dashboard", label: "MARKET INSIDER", icon: Radar, testid: "nav-dashboard" },
  { to: "/analyze", label: "AI SETUP", icon: LineChart, testid: "nav-analyze" },
  { to: "/prediction", label: "PREDICTION", icon: MessageSquare, testid: "nav-prediction" },
  { to: "/history", label: "HISTORY", icon: History, testid: "nav-history" },
  { to: "/settings", label: "SETTINGS", icon: SettingsIcon, testid: "nav-settings" },
];

export default function Sidebar() {
  const { user, logout } = useAuth();
  return (
    <aside className="hidden md:flex w-56 shrink-0 h-full bg-[#050505] border-r border-[#222] flex-col" data-testid="sidebar">
      <Link to="/dashboard" className="px-4 py-4 border-b border-[#222] flex items-center gap-2 group">
        <Terminal className="w-5 h-5 text-[#FFB000]" strokeWidth={1.5} />
        <div className="leading-tight">
          <div className="font-mono text-[11px] tracking-[0.2em] text-[#FFB000]">APEXQUANT</div>
          <div className="font-mono text-[9px] tracking-[0.2em] text-zinc-500">ELITE TERMINAL</div>
        </div>
      </Link>
      <nav className="flex-1 overflow-y-auto py-2">
        {items.map((it) => (
          <NavLink
            key={it.to}
            to={it.to}
            data-testid={it.testid}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-2.5 text-xs font-medium tracking-wide border-l-2 transition-colors ${
                isActive
                  ? "border-l-[#FFB000] bg-[#111] text-[#FFB000]"
                  : "border-l-transparent text-zinc-400 hover:bg-[#111] hover:text-zinc-100"
              }`
            }
          >
            <it.icon className="w-4 h-4" strokeWidth={1.5} />
            <span className="font-mono">{it.label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-[#222] p-3">
        <div className="flex items-center gap-2 mb-3">
          {user?.picture ? (
            <img src={user.picture} alt="" className="w-8 h-8 rounded-none border border-[#333]" />
          ) : (
            <div className="w-8 h-8 border border-[#333] bg-[#111] flex items-center justify-center font-mono text-[#FFB000] text-xs">
              {user?.name?.charAt(0) || "?"}
            </div>
          )}
          <div className="min-w-0">
            <div className="text-[11px] text-zinc-200 truncate" data-testid="user-name">{user?.name}</div>
            <div className="text-[10px] text-zinc-500 truncate font-mono">{user?.email}</div>
          </div>
        </div>
        <button
          data-testid="btn-logout"
          onClick={logout}
          className="w-full font-mono text-[10px] tracking-widest text-zinc-400 border border-[#333] hover:border-[#FF003C] hover:text-[#FF003C] py-1.5 flex items-center justify-center gap-2 transition-colors"
        >
          <LogOut className="w-3 h-3" /> LOGOUT
        </button>
      </div>
    </aside>
  );
}
