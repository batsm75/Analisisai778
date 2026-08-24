import React, { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Globe,
  History as HistoryIcon,
  Settings as SettingsIcon,
  BookOpen,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { useAuth } from "../App";
import api from "../lib/api";

const NAV = [
  { to: "/terminal", label: "ANALISIS", icon: BarChart3, testid: "nav-analyze" },
  { to: "/prediction", label: "PREDIKSI", icon: Globe, testid: "nav-prediction" },
  { to: "/history", label: "ARSIP", icon: HistoryIcon, testid: "nav-history" },
  { to: "/settings", label: "ATUR", icon: SettingsIcon, testid: "nav-settings" },
  { to: "/guide", label: "PANDUAN", icon: BookOpen, testid: "nav-guide" },
];

function Ticker() {
  const [items, setItems] = useState([]);
  useEffect(() => {
    let alive = true;
    const load = async () => {
      try {
        const res = await api.get("/market/ticker");
        if (alive) setItems(res.data.items || []);
      } catch {
        /* ignore */
      }
    };
    load();
    const t = setInterval(load, 30000);
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, []);

  if (!items.length) return null;
  const row = [...items, ...items];
  return (
    <div className="overflow-hidden border-b border-term-line bg-term-bg" data-testid="market-ticker">
      <div className="flex gap-8 py-1.5 whitespace-nowrap animate-ticker w-[200%]">
        {row.map((it, i) => (
          <span key={i} className="text-[11px] flex items-center gap-2">
            <span className="text-term-amber font-semibold">{it.symbol}</span>
            <span className="text-white">{it.price}</span>
            <span className={it.change >= 0 ? "text-term-buy" : "text-term-sell"}>
              {it.change >= 0 ? "▲" : "▼"} {Number(it.change ?? 0).toFixed(2)}%
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}

function Sessions() {
  const [data, setData] = useState(null);
  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.get("/market/sessions");
        setData(res.data);
      } catch {
        /* ignore */
      }
    };
    load();
    const t = setInterval(load, 60000);
    return () => clearInterval(t);
  }, []);
  if (!data) return null;
  return (
    <div className="px-4 py-4 border-t border-term-line" data-testid="session-tracker">
      <div className="label mb-3">SESI PASAR</div>
      <div className="space-y-1.5">
        {data.sessions.map((s) => (
          <div
            key={s.name}
            className={`flex items-center justify-between px-2 py-1.5 border text-[10px] font-bold tracking-widest transition-colors ${
              s.active
                ? "border-term-buy/40 bg-term-buy/10 text-term-buy"
                : "border-term-line text-[#4e565f]"
            }`}
          >
            <span>{s.name}</span>
            <span className={`w-1.5 h-1.5 rounded-full ${s.active ? "bg-term-buy" : "bg-[#333]"}`} />
          </div>
        ))}
      </div>
      {data.killzone && (
        <div className="mt-3 px-2 py-2 border border-term-amber/50 bg-term-amber/10 text-term-amber text-[9px] font-bold tracking-widest text-center animate-pulse">
          {data.killzone} ACTIVE
        </div>
      )}
    </div>
  );
}

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const [clock, setClock] = useState(new Date());
  const navigate = useNavigate();

  useEffect(() => {
    const t = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  const sidebar = (
    <aside className="w-[230px] shrink-0 bg-term-panel border-r border-term-line flex flex-col h-full">
      <button
        onClick={() => {
          navigate("/terminal");
          setOpen(false);
        }}
        className="px-4 py-4 flex items-center gap-2.5 border-b border-term-line hover:bg-term-rail transition-colors text-left"
      >
        <div className="w-8 h-8 bg-term-amber flex items-center justify-center shrink-0">
          <Activity className="w-5 h-5 text-term-bg" strokeWidth={2.6} />
        </div>
        <div>
          <div className="font-display font-black text-base tracking-tight text-white leading-none">
            APEX<span className="text-term-amber">QUANT</span>
          </div>
          <div className="label mt-0.5 text-[8px]">ELITE FX &amp; FUTURES</div>
        </div>
      </button>

      <nav className="py-3">
        {NAV.map(({ to, label, icon: Icon, testid }) => (
          <NavLink
            key={to}
            to={to}
            data-testid={testid}
            onClick={() => setOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-3 text-[11px] font-bold tracking-[0.14em] border-l-2 transition-colors ${
                isActive
                  ? "border-term-amber bg-term-amber/10 text-term-amber"
                  : "border-transparent text-[#7d8794] hover:text-white hover:bg-term-rail"
              }`
            }
          >
            <Icon className="w-4 h-4" />
            {label}
          </NavLink>
        ))}
      </nav>

      <Sessions />

      <div className="mt-auto border-t border-term-line p-4">
        <div className="flex items-center gap-2.5 mb-3">
          {user?.picture ? (
            <img src={user.picture} alt="" className="w-8 h-8 border border-term-line" />
          ) : (
            <div className="w-8 h-8 bg-term-rail" />
          )}
          <div className="min-w-0">
            <div className="text-[11px] text-white font-semibold truncate" data-testid="user-name">
              {user?.name}
            </div>
            <div className="text-[9px] text-[#5b636e] truncate">{user?.email}</div>
          </div>
        </div>
        <button
          data-testid="logout-btn"
          onClick={logout}
          className="w-full flex items-center justify-center gap-2 py-2 border border-term-line text-[10px] font-bold tracking-widest text-[#8b949e] hover:border-term-sell hover:text-term-sell transition-colors"
        >
          <LogOut className="w-3.5 h-3.5" /> KELUAR
        </button>
      </div>
    </aside>
  );

  return (
    <div className="min-h-screen relative z-10 flex flex-col">
      <Ticker />
      <div className="flex flex-1 min-h-0">
        <div className="hidden lg:flex">{sidebar}</div>
        {open && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <div className="h-full">{sidebar}</div>
            <div className="flex-1 bg-black/70" onClick={() => setOpen(false)} />
          </div>
        )}

        <main className="flex-1 min-w-0 flex flex-col">
          <div className="border-b border-term-line bg-term-rail px-4 py-2 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <button
                className="lg:hidden text-term-amber"
                onClick={() => setOpen(!open)}
                data-testid="mobile-menu-btn"
              >
                {open ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
              <div className="label text-term-amber">TERMINAL AKTIF</div>
            </div>
            <div className="flex items-center gap-4">
              <span className="label hidden sm:inline">ANALISIS · BUKAN NASIHAT KEUANGAN</span>
              <span className="label text-white">{clock.toLocaleTimeString("id-ID")}</span>
            </div>
          </div>
          <div className="flex-1 p-4 sm:p-6 lg:p-8">{children}</div>
        </main>
      </div>
    </div>
  );
}
