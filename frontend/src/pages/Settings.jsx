import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { Save } from "lucide-react";
import { MODES, MODE_TFS, PERSONAS, ANALYSIS_METHODS as METHOD_OPTS } from "@/lib/constants";

const STYLES = ["Aggressive", "Balanced", "Standard"];

export default function Settings() {
  const [s, setS] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const r = await api.get("/settings");
        setS(r.data);
      } catch {
        toast.error("Gagal memuat pengaturan");
      }
    })();
  }, []);

  const update = (k, v) => setS((p) => ({ ...p, [k]: v }));

  const save = async () => {
    setSaving(true);
    try {
      const payload = { ...s }; delete payload.user_id; delete payload.updated_at;
      const r = await api.put("/settings", payload);
      setS(r.data);
      toast.success("Pengaturan disimpan");
    } catch (e) {
      toast.error("Gagal menyimpan", { description: e?.response?.data?.detail || e.message });
    } finally { setSaving(false); }
  };

  if (!s) {
    return (
      <AppShell title="Pengaturan" subtitle="KONFIGURASI">
        <div className="panel p-12 text-center font-mono text-xs text-zinc-500 cursor-blink">MEMUAT KONFIGURASI</div>
      </AppShell>
    );
  }

  const tfs = MODE_TFS[s.trading_mode] || [];

  return (
    <AppShell
      title="Pengaturan · Personalisasi"
      subtitle="KONFIGURASI.USER"
      right={
        <button
          data-testid="btn-save-settings"
          onClick={save} disabled={saving}
          className="bg-[#FFB000] text-black hover:bg-[#D4AF37] px-4 py-1.5 font-mono text-[10px] tracking-widest font-bold flex items-center gap-2"
        >
          <Save className="w-3 h-3" /> {saving ? "MENYIMPAN…" : "SIMPAN"}
        </button>
      }
    >
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-12 md:col-span-6">
          <Panel title="PREFERENSI MODE TRADING">
            <div className="p-3 space-y-3">
              <Group label="MODE TRADING" opts={MODES} v={s.trading_mode} setV={(v) => update("trading_mode", v)} tid="trading-mode" />
              <div className="border border-[#FFB000]/40 bg-[#FFB000]/5 px-2.5 py-2">
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest">TIMEFRAME OTOMATIS</div>
                <div className="font-mono text-xs text-[#FFB000] mt-0.5" data-testid="settings-timeframes">{tfs.join(" · ") || "-"}</div>
                <div className="font-mono text-[10px] text-zinc-500 mt-1">
                  Mode ini dipakai otomatis pada semua analisis (live maupun screenshot).
                </div>
              </div>
              <Group label="GAYA ANALISIS" opts={STYLES} v={s.analysis_style} setV={(v) => update("analysis_style", v)} tid="analysis-style" />
              <div className="grid grid-cols-2 gap-2">
                <NumField label="R:R" v={s.rr_ratio} onChange={(v) => update("rr_ratio", v)} step={0.1} tid="rr" />
                <NumField label="JUMLAH TP" v={s.tp_levels} onChange={(v) => update("tp_levels", v)} step={1} tid="tp-levels" />
                <NumField label="RISIKO %" v={s.risk_percent} onChange={(v) => update("risk_percent", v)} step={0.1} tid="risk-percent" />
                <NumField label="LEVERAGE" v={s.leverage} onChange={(v) => update("leverage", v)} step={1} tid="leverage" />
              </div>
            </div>
          </Panel>
        </div>

        <div className="col-span-12 md:col-span-6">
          <Panel title="AI & TAMPILAN">
            <div className="p-3 space-y-3">
              <Group label="PERSONA AI" opts={PERSONAS} v={s.ai_persona} setV={(v) => update("ai_persona", v)} tid="persona" />
              <NumField label="INTERVAL REFRESH (detik)" v={s.refresh_interval_sec} onChange={(v) => update("refresh_interval_sec", v)} step={10} tid="refresh" />
            </div>
          </Panel>
        </div>

        <div className="col-span-12">
          <Panel
            title="METODE ANALISIS"
            right={<span className="text-zinc-500">{(s.analysis_methods || []).length} DIPILIH</span>}
          >
            <div className="p-3">
              <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-2">
                METODE YANG DIPILIH MENJADI FOKUS ANALISIS AI
              </div>
              <div className="flex flex-wrap gap-2" data-testid="methods-grid">
                {METHOD_OPTS.map((m) => {
                  const on = s.analysis_methods?.includes(m);
                  return (
                    <button
                      key={m}
                      data-testid={`method-toggle-${m}`}
                      onClick={() => update("analysis_methods", on ? s.analysis_methods.filter((x) => x !== m) : [...(s.analysis_methods || []), m])}
                      className={`px-3 py-1.5 font-mono text-[10px] tracking-wide border text-left ${on ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400 hover:border-zinc-500"}`}
                    >{m}</button>
                  );
                })}
              </div>
              <div className="mt-3 flex gap-2">
                <button
                  data-testid="methods-select-all"
                  onClick={() => update("analysis_methods", [...METHOD_OPTS])}
                  className="px-3 py-1.5 font-mono text-[10px] tracking-widest border border-[#333] text-zinc-400 hover:border-[#FFB000] hover:text-[#FFB000]"
                >PILIH SEMUA</button>
                <button
                  data-testid="methods-clear"
                  onClick={() => update("analysis_methods", [])}
                  className="px-3 py-1.5 font-mono text-[10px] tracking-widest border border-[#333] text-zinc-400 hover:border-[#FF003C] hover:text-[#FF003C]"
                >KOSONGKAN</button>
              </div>
            </div>
          </Panel>
        </div>

        <div className="col-span-12">
          <Panel title="PAIR FAVORIT">
            <div className="p-3">
              <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">PISAHKAN DENGAN KOMA (mis. BTCUSDT, ETHUSDT, EUR/USD)</div>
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
