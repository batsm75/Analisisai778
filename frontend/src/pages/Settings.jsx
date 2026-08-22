import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { Save, Send, Bot } from "lucide-react";

const MODES = ["Scalping", "Intraday", "Swing"];
const STYLES = ["Aggressive", "Balanced", "Standard"];
const PERSONAS = ["Sniper", "Institutional", "Quant", "Macro"];
const DASH_MODES = ["Pulse", "Momentum", "Titan"];
const METHOD_OPTS = ["SMC", "ICT", "PriceAction", "Wyckoff", "Elliott", "Volume Profile"];

export default function Settings() {
  const [s, setS] = useState(null);
  const [saving, setSaving] = useState(false);
  const [testingTg, setTestingTg] = useState(false);

  useEffect(() => {
    (async () => {
      try { const r = await api.get("/settings"); setS(r.data); } catch { toast.error("Failed to load"); }
    })();
  }, []);

  const update = (k, v) => setS((p) => ({ ...p, [k]: v }));

  const save = async () => {
    setSaving(true);
    try {
      const payload = { ...s }; delete payload.user_id; delete payload.updated_at;
      const r = await api.put("/settings", payload);
      setS(r.data);
      toast.success("Settings saved");
    } catch (e) {
      toast.error("Save failed", { description: e?.response?.data?.detail || e.message });
    } finally { setSaving(false); }
  };

  const sendTgTest = async () => {
    if (!s.telegram_chat_id) { toast.error("Enter Telegram chat_id first"); return; }
    setTestingTg(true);
    try {
      // save first to persist chat_id
      await api.put("/settings", { telegram_chat_id: s.telegram_chat_id, telegram_alerts_enabled: s.telegram_alerts_enabled });
      await api.post("/settings/telegram/test");
      toast.success("Telegram test sent — check your chat");
    } catch (e) {
      toast.error("Telegram test failed", { description: e?.response?.data?.detail || e.message });
    } finally { setTestingTg(false); }
  };

  if (!s) return <AppShell title="Settings" subtitle="CONFIG"><div className="panel p-12 text-center font-mono text-xs text-zinc-500 cursor-blink">LOADING CONFIG</div></AppShell>;

  return (
    <AppShell
      title="Settings · Personalization"
      subtitle="CONFIG.USER"
      right={
        <button
          data-testid="btn-save-settings"
          onClick={save} disabled={saving}
          className="bg-[#FFB000] text-black hover:bg-[#D4AF37] px-4 py-1.5 font-mono text-[10px] tracking-widest font-bold flex items-center gap-2"
        >
          <Save className="w-3 h-3" /> {saving ? "SAVING…" : "SAVE"}
        </button>
      }
    >
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-12 md:col-span-6">
          <Panel title="TRADING DEFAULTS">
            <div className="p-3 space-y-3">
              <Group label="MODE" opts={MODES} v={s.trading_mode} setV={(v) => update("trading_mode", v)} tid="trading-mode" />
              <Group label="ANALYSIS STYLE" opts={STYLES} v={s.analysis_style} setV={(v) => update("analysis_style", v)} tid="analysis-style" />
              <div className="grid grid-cols-2 gap-2">
                <NumField label="R:R" v={s.rr_ratio} onChange={(v) => update("rr_ratio", v)} step={0.1} tid="rr" />
                <NumField label="TP LEVELS" v={s.tp_levels} onChange={(v) => update("tp_levels", v)} step={1} tid="tp-levels" />
                <NumField label="RISK %" v={s.risk_percent} onChange={(v) => update("risk_percent", v)} step={0.1} tid="risk-percent" />
                <NumField label="LEVERAGE" v={s.leverage} onChange={(v) => update("leverage", v)} step={1} tid="leverage" />
              </div>
            </div>
          </Panel>
        </div>

        <div className="col-span-12 md:col-span-6">
          <Panel title="AI & DASHBOARD">
            <div className="p-3 space-y-3">
              <Group label="AI PERSONA" opts={PERSONAS} v={s.ai_persona} setV={(v) => update("ai_persona", v)} tid="persona" />
              <Group label="DASHBOARD MODE" opts={DASH_MODES} v={s.dashboard_mode} setV={(v) => update("dashboard_mode", v)} tid="dashboard-mode" />
              <NumField label="REFRESH INTERVAL (sec)" v={s.refresh_interval_sec} onChange={(v) => update("refresh_interval_sec", v)} step={10} tid="refresh" />
            </div>
          </Panel>
        </div>

        <div className="col-span-12">
          <Panel title="ANALYSIS METHODS">
            <div className="p-3 flex flex-wrap gap-2">
              {METHOD_OPTS.map((m) => {
                const on = s.analysis_methods?.includes(m);
                return (
                  <button
                    key={m}
                    data-testid={`method-toggle-${m}`}
                    onClick={() => update("analysis_methods", on ? s.analysis_methods.filter((x) => x !== m) : [...(s.analysis_methods || []), m])}
                    className={`px-3 py-1.5 font-mono text-[10px] tracking-widest border ${on ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400"}`}
                  >{m}</button>
                );
              })}
            </div>
          </Panel>
        </div>

        <div className="col-span-12">
          <Panel title="TELEGRAM ALERTS · TITAN MODE" right={<Bot className="w-3 h-3 text-[#FFB000]" />}>
            <div className="p-3 space-y-3">
              <div className="text-[11px] text-zinc-400 leading-relaxed">
                Get instant pings when a <span className="text-[#FFB000] font-mono">Titan</span> scan surfaces a BUY/SELL signal ≥ your threshold on any of your <span className="font-mono">Favorite Pairs</span>. Alerts de-dupe per pair for 30 min.
              </div>
              <div className="flex flex-wrap gap-2 items-end">
                <div className="flex-1 min-w-[240px]">
                  <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">TELEGRAM CHAT ID</div>
                  <input
                    type="text"
                    data-testid="telegram-chat-id"
                    value={s.telegram_chat_id || ""}
                    onChange={(e) => update("telegram_chat_id", e.target.value)}
                    placeholder="e.g. 123456789 (from @userinfobot)"
                    className="w-full bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-1.5 rounded-none focus:border-[#FFB000] focus:outline-none"
                  />
                </div>
                <div>
                  <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">THRESHOLD %</div>
                  <input
                    type="number" step="5" min="50" max="99"
                    data-testid="telegram-threshold"
                    value={s.telegram_alert_threshold ?? 80}
                    onChange={(e) => update("telegram_alert_threshold", Number(e.target.value))}
                    className="w-24 bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-1.5 rounded-none focus:border-[#FFB000] focus:outline-none"
                  />
                </div>
                <div>
                  <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">ENABLED</div>
                  <button
                    data-testid="telegram-toggle"
                    onClick={() => update("telegram_alerts_enabled", !s.telegram_alerts_enabled)}
                    className={`px-3 py-1.5 font-mono text-[10px] tracking-widest border ${s.telegram_alerts_enabled ? "border-[#00FF41] text-[#00FF41] bg-[#00FF41]/10" : "border-[#333] text-zinc-400"}`}
                  >{s.telegram_alerts_enabled ? "ON" : "OFF"}</button>
                </div>
                <button
                  data-testid="btn-telegram-test"
                  onClick={sendTgTest} disabled={testingTg}
                  className="px-3 py-1.5 font-mono text-[10px] tracking-widest border border-[#FFB000] text-[#FFB000] hover:bg-[#FFB000]/10 flex items-center gap-2"
                >
                  <Send className="w-3 h-3" /> {testingTg ? "SENDING…" : "SEND TEST"}
                </button>
              </div>
              <div className="text-[10px] font-mono text-zinc-600 border-t border-[#222] pt-2 leading-relaxed">
                To get your chat_id: message <span className="text-[#FFB000]">@userinfobot</span> on Telegram. Then start <span className="text-[#FFB000]">@ApexQuantAlertBot</span> once so it can DM you.
              </div>
            </div>
          </Panel>
        </div>

        <div className="col-span-12">
          <Panel title="FAVORITE PAIRS">
            <div className="p-3">
              <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">COMMA-SEPARATED (e.g. BTCUSDT, ETHUSDT, EUR/USD)</div>
              <input
                type="text"
                data-testid="favorite-pairs"
                value={(s.favorite_pairs || []).join(", ")}
                onChange={(e) => update("favorite_pairs", e.target.value.split(",").map((x) => x.trim()).filter(Boolean))}
                className="w-full bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-1.5 rounded-none focus:border-[#FFB000] focus:outline-none"
              />
            </div>
          </Panel>
        </div>
      </div>
    </AppShell>
  );
}

function Group({ label, opts, v, setV, tid }) {
  return (
    <div>
      <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">{label}</div>
      <div className="flex flex-wrap gap-1">
        {opts.map((o) => (
          <button
            key={o}
            data-testid={`${tid}-${o}`}
            onClick={() => setV(o)}
            className={`px-2.5 py-1.5 font-mono text-[10px] tracking-widest border ${v === o ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400"}`}
          >{o.toUpperCase()}</button>
        ))}
      </div>
    </div>
  );
}

function NumField({ label, v, onChange, step, tid }) {
  return (
    <div>
      <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">{label}</div>
      <input
        type="number" step={step} value={v}
        data-testid={`num-${tid}`}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-1.5 rounded-none focus:border-[#FFB000] focus:outline-none"
      />
    </div>
  );
}
