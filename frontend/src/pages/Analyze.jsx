import React, { useEffect, useState } from "react";
import { useLocation, useNavigate, Link } from "react-router-dom";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { Upload, Radio, X, ImageIcon, Zap, Clock } from "lucide-react";
import { MODE_TFS, MODE_LABEL } from "@/lib/constants";

const DEFAULT_CFG = {
  mode: "Intraday",
  rr: 2,
  tpLevels: 3,
  risk: 1,
  leverage: 10,
  persona: "Institutional",
  methods: ["SMC", "PriceAction"],
};

export default function Analyze() {
  const nav = useNavigate();
  const loc = useLocation();
  const params = new URLSearchParams(loc.search);
  const initialMarket = params.get("market") || "crypto";
  const initialPair = params.get("pair") || "";
  const initialSource = params.get("source") || "upload";

  const [source, setSource] = useState(initialSource);
  const [market, setMarket] = useState(initialMarket);
  const [pair, setPair] = useState(initialPair);
  const [symbols, setSymbols] = useState({ crypto: [], fx: [] });
  const [cfg, setCfg] = useState(DEFAULT_CFG);
  const [images, setImages] = useState([]); // {b64, name}
  const [generating, setGenerating] = useState(false);
  const [phase, setPhase] = useState("");
  const [elapsed, setElapsed] = useState(0);

  const tfs = MODE_TFS[cfg.mode] || MODE_TFS.Intraday;

  useEffect(() => {
    (async () => {
      try {
        const r = await api.get("/market/symbols");
        setSymbols(r.data);
        if (!pair) setPair(r.data[initialMarket]?.[0] || "");
      } catch {
        /* diabaikan */
      }
      try {
        const s = await api.get("/settings");
        const d = s.data;
        setCfg({
          mode: d.trading_mode || DEFAULT_CFG.mode,
          rr: d.rr_ratio ?? DEFAULT_CFG.rr,
          tpLevels: d.tp_levels ?? DEFAULT_CFG.tpLevels,
          risk: d.risk_percent ?? DEFAULT_CFG.risk,
          leverage: d.leverage ?? DEFAULT_CFG.leverage,
          persona: d.ai_persona || DEFAULT_CFG.persona,
          methods: d.analysis_methods?.length ? d.analysis_methods : DEFAULT_CFG.methods,
        });
      } catch {
        /* diabaikan */
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (symbols[market]?.length && !symbols[market].includes(pair)) {
      setPair(symbols[market][0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [market, symbols]);

  const handleFile = (idx, file) => {
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) { toast.error("Ukuran gambar melebihi 5MB"); return; }
    const reader = new FileReader();
    reader.onload = () => {
      const b64 = String(reader.result).split(",", 2)[1];
      setImages((prev) => {
        const copy = [...prev];
        copy[idx] = { b64, name: file.name };
        return copy;
      });
    };
    reader.readAsDataURL(file);
  };

  const removeImage = (idx) => {
    setImages((prev) => { const c = [...prev]; c[idx] = undefined; return c; });
  };

  const commonPayload = {
    market,
    pair,
    mode: cfg.mode,
    risk_percent: cfg.risk,
    leverage: cfg.leverage,
    rr_ratio: cfg.rr,
    tp_levels: cfg.tpLevels,
    ai_persona: cfg.persona,
    analysis_methods: cfg.methods,
  };

  const waitForJob = async (jobId) => {
    const started = Date.now();
    const MAX_MS = 6 * 60 * 1000;
    // polling tiap 3 detik sampai job selesai (menghindari timeout proxy/Cloudflare)
    // eslint-disable-next-line no-constant-condition
    while (true) {
      await new Promise((r) => setTimeout(r, 3000));
      setElapsed(Math.round((Date.now() - started) / 1000));
      let job;
      try {
        const s = await api.get(`/analyses/job/${jobId}`);
        job = s.data;
      } catch (e) {
        if (Date.now() - started > MAX_MS) throw e;
        continue; // jaringan sesaat: coba lagi
      }
      setPhase(job.status === "running" ? "MENJALANKAN ANALISIS AI" : "MENUNGGU ANTRIAN");
      if (job.status === "done" && job.analysis_id) return job.analysis_id;
      if (job.status === "error") throw new Error(job.error || "Analisis gagal");
      if (Date.now() - started > MAX_MS) throw new Error("Analisis terlalu lama, silakan coba lagi");
    }
  };

  const generate = async () => {
    if (!pair) { toast.error("Pilih pair terlebih dahulu"); return; }
    setElapsed(0);
    setPhase("MENGIRIM PERMINTAAN");
    setGenerating(true);
    try {
      let jobId;
      if (source === "upload") {
        const picked = images.map((img, i) => ({ img, tf: tfs[i] })).filter((x) => x.img);
        if (picked.length === 0) { toast.error("Unggah minimal 1 chart"); setGenerating(false); return; }
        const r = await api.post("/analyses/upload", {
          ...commonPayload,
          images_b64: picked.map((x) => x.img.b64),
          timeframes: picked.map((x) => x.tf),
        });
        jobId = r.data.job_id;
      } else {
        const r = await api.post("/analyses/live", commonPayload);
        jobId = r.data.job_id;
      }
      const analysisId = await waitForJob(jobId);
      toast.success("Setup berhasil dibuat");
      nav(`/result/${analysisId}`);
    } catch (e) {
      toast.error("Analisis gagal", { description: e?.response?.data?.detail || e.message });
    } finally {
      setGenerating(false);
      setPhase("");
    }
  };

  return (
    <AppShell title="Setup Trading AI" subtitle={`ANALISIS.${source === "upload" ? "UNGGAH" : "LIVE"}`}>
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-12">
          <Panel title="SUMBER DATA">
            <div className="grid grid-cols-2 gap-2 p-2" data-testid="source-selector">
              {[
                { k: "upload", l: "UNGGAH CHART", icon: Upload, desc: "Screenshot multi-timeframe" },
                { k: "live", l: "DATA LIVE", icon: Radio, desc: "Indikator real-time" },
              ].map((s) => (
                <button
                  key={s.k}
                  data-testid={`source-${s.k}`}
                  onClick={() => setSource(s.k)}
                  className={`p-3 border text-left ${source === s.k ? "border-[#FFB000] bg-[#FFB000]/10" : "border-[#222] hover:border-zinc-500"}`}
                >
                  <div className="flex items-center gap-2">
                    <s.icon className={`w-4 h-4 ${source === s.k ? "text-[#FFB000]" : "text-zinc-400"}`} strokeWidth={1.5} />
                    <span className={`font-mono text-xs tracking-widest ${source === s.k ? "text-[#FFB000]" : "text-zinc-300"}`}>{s.l}</span>
                  </div>
                  <div className="mt-1 text-[10px] text-zinc-500 font-mono">{s.desc}</div>
                </button>
              ))}
            </div>
          </Panel>
        </div>

        <div className="col-span-12 lg:col-span-7 space-y-3">
          <Panel title="INSTRUMEN">
            <div className="p-3 grid grid-cols-2 gap-2">
              <div>
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">MARKET</div>
                <div className="grid grid-cols-2 gap-1">
                  {[{ k: "crypto", l: "CRYPTO" }, { k: "fx", l: "FOREX" }].map((m) => (
                    <button
                      key={m.k} data-testid={`analyze-market-${m.k}`}
                      onClick={() => setMarket(m.k)}
                      className={`py-1.5 font-mono text-xs uppercase border ${market === m.k ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400 hover:border-zinc-500"}`}
                    >{m.l}</button>
                  ))}
                </div>
              </div>
              <div>
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">PAIR</div>
                <select
                  data-testid="analyze-pair-select"
                  value={pair} onChange={(e) => setPair(e.target.value)}
                  className="w-full bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-1.5 rounded-none focus:border-[#FFB000] focus:outline-none"
                >
                  {(symbols[market] || []).map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
            </div>
          </Panel>

          {source === "upload" ? (
            <Panel title={`SCREENSHOT CHART (${tfs.join(" / ")})`} right={<span className="text-zinc-600">MAKS 5MB / GAMBAR</span>}>
              <div className="p-3 grid grid-cols-1 sm:grid-cols-3 gap-2" data-testid="upload-slots">
                {[0, 1, 2].map((i) => {
                  const img = images[i];
                  return (
                    <div key={i} className="border border-dashed border-[#333] hover:border-[#FFB000] transition-colors relative aspect-video bg-[#0A0A0A]">
                      {img ? (
                        <>
                          <img src={`data:image/png;base64,${img.b64}`} alt="" className="w-full h-full object-cover" />
                          <button
                            onClick={() => removeImage(i)}
                            data-testid={`remove-image-${i}`}
                            className="absolute top-1 right-1 bg-black/80 border border-[#333] p-1 hover:border-[#FF003C]"
                          >
                            <X className="w-3 h-3 text-[#FF003C]" />
                          </button>
                          <div className="absolute bottom-1 left-1 font-mono text-[10px] text-[#FFB000] bg-black/80 px-1.5 py-0.5">
                            {tfs[i]}
                          </div>
                        </>
                      ) : (
                        <label className="w-full h-full flex flex-col items-center justify-center cursor-pointer text-zinc-500 hover:text-[#FFB000]">
                          <ImageIcon className="w-6 h-6 mb-1" strokeWidth={1} />
                          <span className="font-mono text-[10px] tracking-widest">CHART {tfs[i]}</span>
                          <span className="font-mono text-[9px] text-zinc-600 mt-1">KLIK UNTUK UNGGAH</span>
                          <input
                            type="file" accept="image/png,image/jpeg,image/webp"
                            data-testid={`upload-input-${i}`}
                            className="hidden"
                            onChange={(e) => handleFile(i, e.target.files?.[0])}
                          />
                        </label>
                      )}
                    </div>
                  );
                })}
              </div>
              <div className="px-3 pb-3 font-mono text-[10px] text-zinc-500 leading-relaxed">
                Slot mengikuti timeframe {tfs.join(", ")} sesuai mode <span className="text-[#FFB000]">{MODE_LABEL[cfg.mode]}</span> di Pengaturan.
              </div>
            </Panel>
          ) : (
            <Panel title="KONFIGURASI DATA LIVE">
              <div className="p-3 space-y-3">
                <div>
                  <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1 flex items-center gap-1">
                    <Clock className="w-3 h-3" /> TIMEFRAME OTOMATIS ({MODE_LABEL[cfg.mode]})
                  </div>
                  <div className="grid grid-cols-3 gap-1" data-testid="auto-timeframes">
                    {tfs.map((t) => (
                      <div key={t} className="py-1.5 text-center font-mono text-xs border border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10">{t}</div>
                    ))}
                  </div>
                  <div className="mt-1 font-mono text-[10px] text-zinc-500">
                    Ketiga timeframe dianalisis bersamaan (top-down) sesuai mode trading.
                  </div>
                </div>
                <div className="border-t border-[#222] pt-3">
                  <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-2">SUMBER DATA</div>
                  <div className="flex flex-wrap gap-2 font-mono text-[10px]">
                    <span className="px-2 py-1 border border-[#00FF41]/40 text-[#00FF41]">
                      {market === "crypto" ? "BINANCE" : "TWELVEDATA"}
                    </span>
                    {market === "crypto" && <span className="px-2 py-1 border border-[#333] text-zinc-500">BITGET (CADANGAN)</span>}
                    <span className="px-2 py-1 border border-[#333] text-zinc-500">EMA / RSI / ATR / MACD</span>
                    {market === "crypto" && pair.startsWith("BTC") && <span className="px-2 py-1 border border-[#FFB000]/40 text-[#FFB000]">SOSOVALUE</span>}
                  </div>
                </div>
              </div>
            </Panel>
          )}
        </div>

        <div className="col-span-12 lg:col-span-5 space-y-3">
          <button
            data-testid="btn-generate-setup"
            disabled={generating}
            onClick={generate}
            className="w-full bg-[#FFB000] text-black hover:bg-[#D4AF37] py-3 font-mono text-xs tracking-[0.3em] font-bold transition-colors disabled:opacity-60 disabled:cursor-wait flex items-center justify-center gap-3"
          >
            <Zap className="w-4 h-4" strokeWidth={2} />
            {generating ? "MEMPROSES…" : "BUAT SETUP"}
          </button>

          <div className="font-mono text-[10px] text-zinc-500 leading-relaxed border border-[#222] p-3">
            Semua parameter (mode, R:R, risiko, leverage, persona, metode analisis) diambil dari{" "}
            <Link to="/settings" className="text-[#FFB000] underline underline-offset-2" data-testid="link-settings">Pengaturan</Link>.
          </div>

          {generating && (
            <Panel title="PIPELINE AI" right={<span className="text-zinc-500">{elapsed}s</span>}>
              <div className="p-3 space-y-1 font-mono text-[11px] text-zinc-400" data-testid="ai-pipeline">
                <div className="type-line">&gt; MENGAMBIL DATA {tfs.join(" / ")}…</div>
                <div className="type-line" style={{ animationDelay: "1.4s" }}>&gt; MENGIRIM KE GEMINI (CADANGAN: DEEPSEEK)…</div>
                <div className="type-line" style={{ animationDelay: "2.8s" }}>&gt; MENYUSUN STRUKTUR MULTI-TIMEFRAME…</div>
                <div className="text-[#FFB000] mt-1">&gt; {phase || "MEMPROSES"} <span className="cursor-blink" /></div>
                <div className="text-zinc-600 mt-1">Analisis berjalan di server — halaman tidak akan timeout.</div>
              </div>
            </Panel>
          )}
        </div>
      </div>
    </AppShell>
  );
}
