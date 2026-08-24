import React, { useEffect, useMemo, useState } from "react";
import { Save, Search, Check, UserCheck, Layers, Loader2, ToggleLeft, ToggleRight } from "lucide-react";
import api from "../lib/api";
import {
  MODES,
  ANALYSIS_STYLES,
  RR_RATIOS,
  TP_LEVELS,
  RISK_OPTIONS,
  LOT_SIZES,
  AI_PERSONAS,
  ANALYSIS_METHODS,
  PIPS_TARGET,
} from "../data/constants";

export default function Settings() {
  const [s, setS] = useState(null);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [q, setQ] = useState("");

  useEffect(() => {
    (async () => {
      const res = await api.get("/settings");
      setS(res.data);
    })();
  }, []);

  const filteredMethods = useMemo(
    () => ANALYSIS_METHODS.filter((m) => m.toLowerCase().includes(q.toLowerCase())),
    [q]
  );

  if (!s)
    return (
      <div className="flex items-center gap-3 label">
        <Loader2 className="w-4 h-4 animate-spin text-term-amber" /> MEMUAT PENGATURAN
      </div>
    );

  const set = (k, v) => setS({ ...s, [k]: v });

  const toggleMethod = (m) => {
    const cur = s.methods || [];
    set("methods", cur.includes(m) ? cur.filter((x) => x !== m) : [...cur, m]);
  };

  const save = async () => {
    setSaving(true);
    setMsg("");
    try {
      const payload = {
        mode: s.mode,
        analysisType: s.analysisType,
        rr: s.rr,
        tpLevel: s.tpLevel,
        risk: s.risk,
        methods: s.methods || [],
        leverage: Number(s.leverage) || 20,
        lotSize: s.lotSize,
        showPips: !!s.showPips,
        aiPersona: s.aiPersona,
        confidenceThreshold: Number(s.confidenceThreshold) || 70,
        requireDualVerification: !!s.requireDualVerification,
      };
      const res = await api.put("/settings", payload);
      setS(res.data);
      setMsg("Pengaturan tersimpan.");
    } catch (e) {
      setMsg(e?.response?.data?.detail || "Gagal menyimpan.");
    } finally {
      setSaving(false);
    }
  };

  const Row = ({ label, children }) => (
    <div>
      <div className="label mb-2">{label}</div>
      {children}
    </div>
  );

  return (
    <div className="max-w-[1400px] mx-auto space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display font-black text-2xl tracking-tight text-white">ATUR / PERSONALISASI</h1>
          <p className="label mt-1">PERSONA AI &amp; METODE ANALISIS SALING TERINTEGRASI</p>
        </div>
        <div className="flex items-center gap-3">
          {msg && <span className="label text-term-amber" data-testid="settings-msg">{msg}</span>}
          <button data-testid="save-settings-btn" onClick={save} disabled={saving} className="btn-amber px-6 py-3 text-xs flex items-center gap-2">
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />} SIMPAN
          </button>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <div className="panel p-5 space-y-4">
          <div className="label text-term-amber">PARAMETER TRADING</div>
          <div className="grid sm:grid-cols-2 gap-3">
            <Row label="TRADING MODE">
              <select className="term-input text-xs" data-testid="settings-mode" value={s.mode} onChange={(e) => set("mode", e.target.value)}>
                {MODES.map((m) => <option key={m}>{m}</option>)}
              </select>
              <div className="label mt-2 text-term-amber">TARGET: {PIPS_TARGET[s.mode]}</div>
            </Row>
            <Row label="ANALYSIS STYLE">
              <select className="term-input text-xs" data-testid="settings-style" value={s.analysisType} onChange={(e) => set("analysisType", e.target.value)}>
                {ANALYSIS_STYLES.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Row>
            <Row label="R:R RATIO">
              <select className="term-input text-xs" data-testid="settings-rr" value={s.rr} onChange={(e) => set("rr", e.target.value)}>
                {RR_RATIOS.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Row>
            <Row label="TP LEVEL">
              <select className="term-input text-xs" data-testid="settings-tp" value={s.tpLevel} onChange={(e) => set("tpLevel", e.target.value)}>
                {TP_LEVELS.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Row>
            <Row label="RISK PERCENTAGE">
              <select className="term-input text-xs" data-testid="settings-risk" value={s.risk} onChange={(e) => set("risk", e.target.value)}>
                {RISK_OPTIONS.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Row>
            <Row label="LOT SIZE (FX)">
              <select className="term-input text-xs" data-testid="settings-lot" value={s.lotSize} onChange={(e) => set("lotSize", e.target.value)}>
                {LOT_SIZES.map((m) => <option key={m}>{m}</option>)}
              </select>
            </Row>
          </div>

          <Row label={`LEVERAGE (FUTURES) · ${s.leverage}x`}>
            <input
              data-testid="settings-leverage"
              type="range"
              min="1"
              max="125"
              value={s.leverage}
              onChange={(e) => set("leverage", e.target.value)}
              className="w-full accent-[#ffb000]"
            />
          </Row>

          <Row label={`AMBANG CONFIDENCE · ${s.confidenceThreshold}%`}>
            <input
              data-testid="settings-confidence"
              type="range"
              min="0"
              max="100"
              value={s.confidenceThreshold}
              onChange={(e) => set("confidenceThreshold", e.target.value)}
              className="w-full accent-[#ffb000]"
            />
          </Row>

          <div className="space-y-2">
            {[
              ["showPips", "TAMPILKAN PIPS DI HASIL"],
              ["requireDualVerification", "VERIFIKASI SEKUNDER AI"],
            ].map(([k, label]) => (
              <button
                key={k}
                data-testid={`toggle-${k}`}
                onClick={() => set(k, !s[k])}
                className="w-full flex items-center justify-between px-3 py-3 border border-term-line hover:border-term-amber/50 transition-colors"
              >
                <span className="label">{label}</span>
                {s[k] ? <ToggleRight className="w-7 h-7 text-term-amber" /> : <ToggleLeft className="w-7 h-7 text-[#4e565f]" />}
              </button>
            ))}
          </div>
        </div>

        <div className="panel p-5" data-testid="persona-panel">
          <div className="flex items-center gap-2 mb-2">
            <UserCheck className="w-3.5 h-3.5 text-term-amber" />
            <span className="label text-term-amber">DASHBOARD PERSONA AI</span>
          </div>
          <p className="text-[11px] text-[#8b949e] leading-relaxed mb-4">
            Persona memengaruhi cara AI membaca pasar, agresivitas setup, dan gaya penjelasan pada
            analisis maupun prediksi.
          </p>
          <div className="space-y-1.5 max-h-[560px] overflow-y-auto pr-1">
            {AI_PERSONAS.map((p) => {
              const active = s.aiPersona === p.name;
              return (
                <button
                  key={p.name}
                  data-testid={`persona-${p.name.split(" ")[0].toLowerCase()}`}
                  onClick={() => set("aiPersona", p.name)}
                  className={`w-full text-left px-4 py-3 border-l-2 transition-colors ${
                    active
                      ? "border-l-term-amber bg-term-amber/10"
                      : "border-l-term-line bg-term-bg hover:bg-term-rail"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className={`text-xs font-bold ${active ? "text-term-amber" : "text-white"}`}>{p.name}</span>
                    {active && <Check className="w-3.5 h-3.5 text-term-amber shrink-0" />}
                  </div>
                  <div className="text-[11px] text-[#8b949e] mt-1 leading-relaxed">{p.desc}</div>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      <div className="panel p-5" data-testid="methods-panel">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <div className="flex items-center gap-2">
            <Layers className="w-3.5 h-3.5 text-term-amber" />
            <span className="label text-term-amber">METODE ANALISIS · {(s.methods || []).length} DIPILIH</span>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="w-3.5 h-3.5 text-[#4e565f] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              data-testid="method-search"
              className="term-input text-xs pl-9"
              placeholder="Cari metode..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
        </div>
        <p className="text-[11px] text-[#8b949e] leading-relaxed mb-4">
          Metode yang dipilih akan dipakai AI sebagai kerangka baca pasar dan berinteraksi dengan
          persona aktif untuk membentuk setup serta prediksi.
        </p>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-1.5 max-h-[420px] overflow-y-auto pr-1">
          {filteredMethods.map((m) => {
            const active = (s.methods || []).includes(m);
            return (
              <button
                key={m}
                data-testid={`method-${m.replace(/[^a-zA-Z0-9]/g, "-").toLowerCase()}`}
                onClick={() => toggleMethod(m)}
                className={`text-left px-3 py-2.5 text-[11px] border flex items-center justify-between gap-2 transition-colors ${
                  active
                    ? "border-term-amber/60 bg-term-amber/10 text-term-amber"
                    : "border-term-line text-[#8b949e] hover:text-white hover:border-[#333a44]"
                }`}
              >
                <span className="truncate">{m}</span>
                {active && <Check className="w-3 h-3 shrink-0" />}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
