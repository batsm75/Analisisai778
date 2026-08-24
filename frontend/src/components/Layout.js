import React, { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Globe,
  History as HistoryIcon,
  Settings as SettingsIcon,
  BookOpen,
} from "lucide-react";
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

function SessionStrip() {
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
    <div className="flex items-center gap-1.5 overflow-x-auto" data-testid="session-tracker">
      {data.sessions.map((s) => (
        <span
          key={s.name}
          className={`px-2 py-1 border text-[9px] font-bold tracking-widest whitespace-nowrap ${
            s.active ? "border-term-buy/40 bg-term-buy/10 text-term-buy" : "border-term-line text-[#4e565f]"
          }`}
        >
          {s.name}
        </span>
      ))}
      {data.killzone && (
        <span className="px-2 py-1 border border-term-amber/50 bg-term-amber/10 text-term-amber text-[9px] font-bold tracking-widest whitespace-nowrap animate-pulse">
          {data.killzone}
        </span>
      )}
    </div>
  );
}

export default function Layout({ children }) {
  const [clock, setClock] = useState(new Date());
  const navigate = useNavigate();

  useEffect(() => {
    const t = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="min-h-screen relative z-10 flex flex-col">
      <Ticker />

      <header className="border-b border-term-line bg-term-rail px-3 sm:px-5 py-2.5 flex items-center justify-between gap-3 sticky top-0 z-40 backdrop-blur">
        <button
          onClick={() => navigate("/terminal")}
          className="flex items-center gap-2.5 shrink-0"
          data-testid="brand-btn"
        >
          <div className="w-8 h-8 bg-term-amber flex items-center justify-center">
            <Activity className="w-5 h-5 text-term-bg" strokeWidth={2.6} />
          </div>
          <div className="text-left">
            <div className="font-display font-black text-base tracking-tight text-white leading-none">
              APEX<span className="text-term-amber">QUANT</span>
            </div>
            <div className="label mt-0.5 text-[8px]">ELITE FX &amp; FUTURES</div>
          </div>
        </button>

        <div className="hidden md:block flex-1 px-4">
          <SessionStrip />
        </div>

        <div className="text-right shrink-0">
          <div className="label text-white">{clock.toLocaleTimeString("id-ID")}</div>
          <div className="label text-[8px] hidden sm:block">ANALISIS · BUKAN NASIHAT KEUANGAN</div>
        </div>
      </header>

      <div className="md:hidden px-3 py-2 border-b border-term-line bg-term-bg">
        <SessionStrip />
      </div>

      <main className="flex-1 p-3 sm:p-5 lg:p-8 pb-28">{children}</main>

      <nav
        className="fixed bottom-0 left-0 right-0 z-50 bg-term-panel/95 backdrop-blur border-t border-term-line"
        data-testid="bottom-nav"
      >
        <div className="max-w-3xl mx-auto grid grid-cols-5">
          {NAV.map(({ to, label, icon: Icon, testid }) => (
            <NavLink
              key={to}
              to={to}
              data-testid={testid}
              className={({ isActive }) =>
                `relative flex flex-col items-center justify-center gap-1 py-2.5 transition-colors ${
                  isActive ? "text-term-amber" : "text-[#6f7885] hover:text-white"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span
                    className={`absolute top-0 h-[2px] w-8 transition-all ${
                      isActive ? "bg-term-amber" : "bg-transparent"
                    }`}
                  />
                  <Icon className="w-[18px] h-[18px]" />
                  <span className="text-[8px] font-bold tracking-[0.14em]">{label}</span>
                </>
              )}
            </NavLink>
          ))}
        </div>
        <div className="h-[env(safe-area-inset-bottom)]" />
      </nav>
    </div>
  );
}
