import React, { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { Upload, Radio, X, ImageIcon, Zap } from "lucide-react";

const MODES = ["Scalping", "Intraday", "Swing"];
const PERSONAS = ["Sniper", "Institutional", "Quant", "Macro"];
const METHOD_OPTS = ["SMC", "ICT", "PriceAction", "Wyckoff", "Elliott", "Volume Profile"];
const TIMEFRAMES_UP = ["D1", "H4", "H1", "M15", "M5"];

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
  const [mode, setMode] = useState("Intraday");
  const [rr, setRr] = useState(2);
  const [tpLevels, setTpLevels] = useState(3);
  const [risk, setRisk] = useState(1);
  const [leverage, setLeverage] = useState(10);
  const [persona, setPersona] = useState("Institutional");
  const [methods, setMethods] = useState(["SMC", "PriceAction"]);
  const [timeframe, setTimeframe] = useState("1h");
  const [images, setImages] = useState([]); // {b64, name, tf}
  const [tfs, setTfs] = useState(["H4", "H1", "M15"]);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const r = await api.get("/market/symbols");
        setSymbols(r.data);
        if (!pair) setPair(r.data[initialMarket]?.[0] || "");
      } catch {}
      try {
        const s = await api.get("/settings");
        const d = s.data;
        setMode(d.trading_mode); setRr(d.rr_ratio); setTpLevels(d.tp_levels);
        setRisk(d.risk_percent); setLeverage(d.leverage); setPersona(d.ai_persona);
        setMethods(d.analysis_methods || methods);
      } catch {}
    })();
    // eslint-disable-next-line
  }, []);

  useEffect(() => {
    if (symbols[market]?.length && !symbols[market].includes(pair)) {
      setPair(symbols[market][0]);
    }
  }, [market, symbols]);

  const handleFile = async (idx, file) => {
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) { toast.error("Image > 5MB"); return; }
    const reader = new FileReader();
    reader.onload = () => {
      const b64 = String(reader.result).split(",", 2)[1];
      setImages((prev) => {
        const copy = [...prev];
        copy[idx] = { b64, name: file.name, tf: tfs[idx] || `IMG${idx + 1}` };
        return copy;
      });
    };
    reader.readAsDataURL(file);
  };

  const removeImage = (idx) => {
    setImages((prev) => { const c = [...prev]; c[idx] = undefined; return c; });
  };

  const toggleMethod = (m) => {
    setMethods((prev) => prev.includes(m) ? prev.filter((x) => x !== m) : [...prev, m]);
  };

  const generate = async () => {
    if (source === "upload") {
      const imgs = images.filter(Boolean);
      if (imgs.length === 0) { toast.error("Upload at least 1 chart"); return; }
      setGenerating(true);
      try {
        const r = await api.post("/analyses/upload", {
          market, pair, mode,
          images_b64: imgs.map((i) => i.b64),
          timeframes: imgs.map((i) => i.tf),
          risk_percent: risk, leverage, rr_ratio: rr, tp_levels: tpLevels,
          ai_persona: persona, analysis_methods: methods,
        });
        toast.success("Setup generated");
        nav(`/result/${r.data.analysis_id}`);
      } catch (e) {
        toast.error("Generation failed", { description: e?.response?.data?.detail || e.message });
      } finally { setGenerating(false); }
    } else {
      if (!pair) { toast.error("Select a pair"); return; }
      setGenerating(true);
      try {
        const r = await api.post("/analyses/live", {
          market, pair, mode, timeframe,
          risk_percent: risk, leverage, rr_ratio: rr, tp_levels: tpLevels,
          ai_persona: persona, analysis_methods: methods,
        });
        toast.success("Live setup generated");
        nav(`/result/${r.data.analysis_id}`);
      } catch (e) {
        toast.error("Generation failed", { description: e?.response?.data?.detail || e.message });
      } finally { setGenerating(false); }
    }
  };

  return (
    <AppShell title="AI Trading Setup" subtitle={`ANALYZE.${source.toUpperCase()}`}>
      <div className="grid grid-cols-12 gap-3">
        {/* Source selector */}
        <div className="col-span-12">
          <Panel title="SOURCE">
            <div className="grid grid-cols-2 gap-2 p-2" data-testid="source-selector">
              {[
                { k: "upload", l: "UPLOAD CHART", icon: Upload, desc: "Multi-TF screenshots" },
                { k: "live", l: "LIVE DATA", icon: Radio, desc: "Real-time indicators" },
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

        {/* Left: main input */}
        <div className="col-span-12 lg:col-span-7 space-y-3">
          <Panel title="INSTRUMENT">
            <div className="p-3 grid grid-cols-2 gap-2">
              <div>
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">MARKET</div>
                <div className="grid grid-cols-2 gap-1">
                  {["crypto", "fx"].map((m) => (
                    <button
                      key={m} data-testid={`analyze-market-${m}`}
                      onClick={() => setMarket(m)}
                      className={`py-1.5 font-mono text-xs uppercase border ${market === m ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400 hover:border-zinc-500"}`}
                    >{m}</button>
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
            <Panel title="CHART SCREENSHOTS (up to 3)" right={<span className="text-zinc-600">MAX 5MB EACH</span>}>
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
                            <select
                              value={img.tf} onChange={(e) => setImages((p) => { const c = [...p]; c[i] = { ...c[i], tf: e.target.value }; return c; })}
                              className="bg-transparent text-[#FFB000] outline-none font-mono text-[10px]"
                            >
                              {TIMEFRAMES_UP.map((t) => <option key={t} className="bg-black" value={t}>{t}</option>)}
                            </select>
                          </div>
                        </>
                      ) : (
                        <label className="w-full h-full flex flex-col items-center justify-center cursor-pointer text-zinc-500 hover:text-[#FFB000]">
                          <ImageIcon className="w-6 h-6 mb-1" strokeWidth={1} />
                          <span className="font-mono text-[10px] tracking-widest">CHART {i + 1}</span>
                          <span className="font-mono text-[9px] text-zinc-600 mt-1">{tfs[i] || ""}</span>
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
            </Panel>
          ) : (
            <Panel title="LIVE DATA CONFIG">
              <div className="p-3 grid grid-cols-2 gap-2">
                <div>
                  <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">TIMEFRAME</div>
                  <div className="grid grid-cols-4 gap-1">
                    {["15m", "1h", "4h", "1d"].map((t) => (
                      <button
                        key={t} data-testid={`tf-${t}`}
                        onClick={() => setTimeframe(t)}
                        className={`py-1.5 font-mono text-xs border ${timeframe === t ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400 hover:border-zinc-500"}`}
                      >{t}</button>
                    ))}
                  </div>
                </div>
                <div className="col-span-2 mt-2 border-t border-[#222] pt-3">
                  <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-2">DATA SOURCES</div>
                  <div className="flex flex-wrap gap-2 font-mono text-[10px]">
                    <span className="px-2 py-1 border border-[#00FF41]/40 text-[#00FF41]">
                      {market === "crypto" ? "BINANCE" : "TWELVEDATA"}
                    </span>
                    {market === "crypto" && <span className="px-2 py-1 border border-[#333] text-zinc-500">BITGET (FALLBACK)</span>}
                    <span className="px-2 py-1 border border-[#333] text-zinc-500">EMA / RSI / ATR / MACD</span>
                    {market === "crypto" && pair.startsWith("BTC") && <span className="px-2 py-1 border border-[#FFB000]/40 text-[#FFB000]">SOSOVALUE</span>}
                  </div>
                </div>
              </div>
            </Panel>
          )}
        </div>

        {/* Right: params */}
        <div className="col-span-12 lg:col-span-5 space-y-3">
          <Panel title="PARAMETERS">
            <div className="p-3 space-y-3">
              <div>
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">MODE</div>
                <div className="grid grid-cols-3 gap-1">
                  {MODES.map((m) => (
                    <button
                      key={m} data-testid={`param-mode-${m}`}
                      onClick={() => setMode(m)}
                      className={`py-1.5 font-mono text-[10px] tracking-widest border ${mode === m ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400"}`}
                    >{m.toUpperCase()}</button>
                  ))}
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <NumField label="RISK %" v={risk} setV={setRisk} step={0.1} min={0.1} max={10} tid="param-risk" />
                <NumField label="LEVERAGE" v={leverage} setV={setLeverage} step={1} min={1} max={125} tid="param-leverage" />
                <NumField label="R:R" v={rr} setV={setRr} step={0.1} min={0.5} max={10} tid="param-rr" />
                <NumField label="TP LEVELS" v={tpLevels} setV={setTpLevels} step={1} min={1} max={5} tid="param-tps" />
              </div>
              <div>
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">AI PERSONA</div>
                <div className="grid grid-cols-4 gap-1">
                  {PERSONAS.map((p) => (
                    <button
                      key={p} data-testid={`persona-${p}`}
                      onClick={() => setPersona(p)}
                      className={`py-1.5 font-mono text-[10px] tracking-widest border ${persona === p ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400"}`}
                    >{p.toUpperCase()}</button>
                  ))}
                </div>
              </div>
              <div>
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">METHODS</div>
                <div className="flex flex-wrap gap-1">
                  {METHOD_OPTS.map((m) => (
                    <button
                      key={m}
                      onClick={() => toggleMethod(m)}
                      data-testid={`method-${m}`}
                      className={`px-2 py-1 font-mono text-[10px] border ${methods.includes(m) ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400"}`}
                    >{m}</button>
                  ))}
                </div>
              </div>
            </div>
          </Panel>

          <button
            data-testid="btn-generate-setup"
            disabled={generating}
            onClick={generate}
            className="w-full bg-[#FFB000] text-black hover:bg-[#D4AF37] py-3 font-mono text-xs tracking-[0.3em] font-bold transition-colors disabled:opacity-60 disabled:cursor-wait flex items-center justify-center gap-3"
          >
            <Zap className="w-4 h-4" strokeWidth={2} />
            {generating ? "GENERATING…" : "GENERATE SETUP"}
          </button>

          {generating && (
            <Panel title="AI PIPELINE">
              <div className="p-3 space-y-1 font-mono text-[11px] text-zinc-400">
                <div className="type-line">&gt; DISPATCHING TO GEMINI 2.5 PRO…</div>
                <div className="type-line" style={{ animationDelay: "1.4s" }}>&gt; PARSING MULTI-TF STRUCTURE…</div>
                <div className="type-line" style={{ animationDelay: "2.8s" }}>&gt; DEEPSEEK VERIFYING SETUP…</div>
                <div className="cursor-blink text-[#FFB000] mt-1">&gt; </div>
              </div>
            </Panel>
          )}
        </div>
      </div>
    </AppShell>
  );
}

function NumField({ label, v, setV, step, min, max, tid }) {
  return (
    <div>
      <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">{label}</div>
      <input
        type="number" step={step} min={min} max={max}
        value={v} onChange={(e) => setV(Number(e.target.value))}
        data-testid={tid}
        className="w-full bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-1.5 rounded-none focus:border-[#FFB000] focus:outline-none"
      />
    </div>
  );
}
