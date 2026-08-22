import React, { useEffect, useState, useCallback } from "react";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import SignalBadge from "@/components/SignalBadge";
import Confidence from "@/components/Confidence";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { RefreshCw, Zap, Activity, Crown } from "lucide-react";
import { Link } from "react-router-dom";

const MODES = [
  { key: "Pulse", label: "PULSE", icon: Activity, desc: "Momentum + confluence" },
  { key: "Momentum", label: "MOMENTUM", icon: Zap, desc: "Trend + breakout" },
  { key: "Titan", label: "TITAN", icon: Crown, desc: "Institutional macro" },
];

export default function Dashboard() {
  const [market, setMarket] = useState("crypto");
  const [mode, setMode] = useState("Pulse");
  const [signal, setSignal] = useState("ALL");
  const [minConf, setMinConf] = useState(0);
  const [signals, setSignals] = useState([]);
  const [sessions, setSessions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [generatedAt, setGeneratedAt] = useState("");

  const load = useCallback(async (force = false) => {
    setRefreshing(true);
    try {
      const params = {
        market, mode, min_confidence: minConf,
        ...(signal !== "ALL" ? { signal_type: signal } : {}),
        force_refresh: force,
      };
      const r = await api.get("/dashboard/signals", { params });
      setSignals(r.data.signals || []);
      setGeneratedAt(r.data.generated_at || "");
    } catch (e) {
      toast.error("Failed to load signals", { description: e?.response?.data?.detail || e.message });
    } finally {
      setRefreshing(false); setLoading(false);
    }
  }, [market, mode, signal, minConf]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    const id = setInterval(() => load(false), 90000);
    return () => clearInterval(id);
  }, [load]);

  useEffect(() => {
    (async () => {
      try {
        const r = await api.get("/dashboard/sessions");
        setSessions(r.data);
      } catch {}
    })();
    const id = setInterval(async () => {
      try { const r = await api.get("/dashboard/sessions"); setSessions(r.data); } catch {}
    }, 60000);
    return () => clearInterval(id);
  }, []);

  return (
    <AppShell
      title="Market Insider Dashboard"
      subtitle={`SCAN.${mode.toUpperCase()} / ${market.toUpperCase()}`}
      right={
        <button
          data-testid="btn-refresh-signals"
          onClick={() => load(true)}
          className="border border-[#333] hover:border-[#FFB000] hover:text-[#FFB000] text-zinc-400 px-3 py-1.5 font-mono text-[10px] tracking-widest flex items-center gap-2 transition-colors"
        >
          <RefreshCw className={`w-3 h-3 ${refreshing ? "animate-spin" : ""}`} />
          RESCAN
        </button>
      }
    >
      <div className="grid grid-cols-12 gap-3">
        {/* Session tracker */}
        <div className="col-span-12 md:col-span-8">
          <Panel title="MARKET SESSIONS (UTC)">
            <div className="p-3 grid grid-cols-2 sm:grid-cols-4 gap-2" data-testid="sessions-grid">
              {(sessions?.sessions || []).map((s) => (
                <div key={s.name} className={`border p-2 ${s.active ? "border-[#00FF41] bg-[#00FF41]/5" : "border-[#222]"}`}>
                  <div className="font-mono text-[10px] tracking-widest text-zinc-500">{s.name.toUpperCase()}</div>
                  <div className="font-mono text-xs mt-1 flex items-center justify-between">
                    <span className={s.active ? "text-[#00FF41]" : "text-zinc-500"}>{s.active ? "OPEN" : "CLOSED"}</span>
                    <span className="text-zinc-600">{s.range_utc}</span>
                  </div>
                </div>
              ))}
            </div>
            <div className="px-3 py-2 border-t border-[#222]">
              <div className="font-mono text-[10px] tracking-widest text-zinc-500 mb-2">KILLZONES</div>
              <div className="flex flex-wrap gap-2">
                {(sessions?.killzones || []).map((k) => (
                  <span key={k.name} className={`font-mono text-[10px] px-2 py-1 border ${k.active ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#222] text-zinc-500"}`}>
                    {k.name} · {k.range_utc}
                  </span>
                ))}
              </div>
            </div>
          </Panel>
        </div>

        {/* Filter panel */}
        <div className="col-span-12 md:col-span-4">
          <Panel title="FILTERS">
            <div className="p-3 space-y-3">
              <div>
                <div className="font-mono text-[10px] text-zinc-500 mb-1.5 tracking-widest">MARKET</div>
                <div className="grid grid-cols-2 gap-1">
                  {["crypto", "fx"].map((m) => (
                    <button
                      key={m}
                      data-testid={`filter-market-${m}`}
                      onClick={() => setMarket(m)}
                      className={`py-1.5 font-mono text-xs uppercase border ${market === m ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400 hover:border-zinc-500"}`}
                    >{m}</button>
                  ))}
                </div>
              </div>
              <div>
                <div className="font-mono text-[10px] text-zinc-500 mb-1.5 tracking-widest">SIGNAL</div>
                <div className="grid grid-cols-4 gap-1">
                  {["ALL", "BUY", "SELL", "NEUTRAL"].map((s) => (
                    <button
                      key={s}
                      data-testid={`filter-signal-${s}`}
                      onClick={() => setSignal(s)}
                      className={`py-1.5 font-mono text-[10px] uppercase border ${signal === s ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400 hover:border-zinc-500"}`}
                    >{s}</button>
                  ))}
                </div>
              </div>
              <div>
                <div className="flex items-center justify-between mb-1">
                  <span className="font-mono text-[10px] text-zinc-500 tracking-widest">MIN CONF</span>
                  <span className="font-mono text-xs text-[#FFB000]">{minConf}%</span>
                </div>
                <input
                  data-testid="filter-min-conf"
                  type="range" min="0" max="100" step="5"
                  value={minConf}
                  onChange={(e) => setMinConf(Number(e.target.value))}
                  className="w-full accent-[#FFB000]"
                />
              </div>
            </div>
          </Panel>
        </div>

        {/* Mode selector */}
        <div className="col-span-12">
          <Panel title="ANALYSIS MODE" right={<span className="text-zinc-600 font-mono">{generatedAt.slice(11, 19)} UTC</span>}>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 p-2" data-testid="mode-selector">
              {MODES.map((m) => (
                <button
                  key={m.key}
                  data-testid={`mode-${m.key.toLowerCase()}`}
                  onClick={() => setMode(m.key)}
                  className={`p-3 border text-left transition-colors ${mode === m.key ? "border-[#FFB000] bg-[#FFB000]/10" : "border-[#222] hover:border-zinc-500"}`}
                >
                  <div className="flex items-center gap-2">
                    <m.icon className={`w-4 h-4 ${mode === m.key ? "text-[#FFB000]" : "text-zinc-400"}`} strokeWidth={1.5} />
                    <span className={`font-mono text-xs tracking-widest ${mode === m.key ? "text-[#FFB000]" : "text-zinc-300"}`}>{m.label}</span>
                  </div>
                  <div className="mt-1 text-[10px] text-zinc-500 font-mono">{m.desc}</div>
                </button>
              ))}
            </div>
          </Panel>
        </div>

        {/* Signal grid */}
        <div className="col-span-12">
          {loading ? (
            <div className="panel p-12 text-center font-mono text-xs text-zinc-500 cursor-blink">SCANNING MARKETS</div>
          ) : signals.length === 0 ? (
            <div className="panel p-12 text-center">
              <div className="font-mono text-xs text-zinc-500">NO SIGNALS MATCH CURRENT FILTERS</div>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3" data-testid="signals-grid">
              {signals.map((s) => (
                <div
                  key={s.signal_id}
                  data-testid={`signal-card-${s.pair}`}
                  className={`panel p-3 flex flex-col gap-2 ${s.signal === "BUY" ? "glow-buy" : s.signal === "SELL" ? "glow-sell" : ""}`}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="font-mono text-sm font-bold text-zinc-100">{s.pair}</div>
                      <div className="font-mono text-[10px] text-zinc-500 uppercase">{s.market}</div>
                    </div>
                    <SignalBadge signal={s.signal} size="md" testId={`signal-badge-${s.pair}`} />
                  </div>
                  <div className="flex items-end justify-between">
                    <div className="font-mono text-lg font-bold tabular text-zinc-100">
                      {Number(s.price).toLocaleString(undefined, { maximumFractionDigits: 4 })}
                    </div>
                    <div className={`font-mono text-xs tabular ${s.change_24h >= 0 ? "text-[#00FF41]" : "text-[#FF003C]"}`}>
                      {s.change_24h >= 0 ? "+" : ""}{Number(s.change_24h).toFixed(2)}%
                    </div>
                  </div>
                  <Confidence value={s.confidence} />
                  <div className="text-[11px] text-zinc-400 leading-snug line-clamp-3">{s.reason}</div>
                  <div className="pt-2 mt-auto border-t border-[#222] grid grid-cols-2 gap-2 font-mono text-[9px] tracking-widest">
                    <div>
                      <div className="text-zinc-600">MOMENTUM</div>
                      <div className="text-zinc-300">{s.momentum}</div>
                    </div>
                    <div>
                      <div className="text-zinc-600">FLOW</div>
                      <div className="text-zinc-300">{s.institutional_activity}</div>
                    </div>
                  </div>
                  <Link
                    to={`/analyze?market=${s.market}&pair=${encodeURIComponent(s.pair)}&source=live`}
                    className="mt-1 text-center py-1.5 border border-[#333] hover:border-[#FFB000] hover:text-[#FFB000] text-zinc-400 font-mono text-[10px] tracking-widest transition-colors"
                    data-testid={`deep-analyze-${s.pair}`}
                  >
                    DEEP ANALYZE →
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
