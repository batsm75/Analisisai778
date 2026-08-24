import React, { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Upload,
  Play,
  Radio,
  ImageIcon,
  Check,
  AlertCircle,
  Loader2,
  ScanLine,
  X,
} from "lucide-react";
import api from "../lib/api";
import { MODE_TFS, PIPS_TARGET, MODES, RR_RATIOS, TP_LEVELS, RISK_OPTIONS, LOT_SIZES } from "../data/constants";
import { TVChart } from "../components/TradingView";

const MAX_BYTES = 6 * 1024 * 1024;
const OK_TYPES = ["image/png", "image/jpeg", "image/jpg", "image/webp"];

export default function Analyze() {
  const navigate = useNavigate();
  const [settings, setSettings] = useState(null);
  const [market, setMarket] = useState("FUTURES");
  const [pair, setPair] = useState("");
  const [dataMode, setDataMode] = useState("live");
  const [mode, setMode] = useState("Scalping");
  const [risk, setRisk] = useState("2%");
  const [rr, setRr] = useState("1:2");
  const [tpLevel, setTpLevel] = useState("TP3");
  const [leverage, setLeverage] = useState(20);
  const [lotSize, setLotSize] = useState("0.01");
  const [files, setFiles] = useState([null, null, null]);
  const [previews, setPreviews] = useState([null, null, null]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [symbols, setSymbols] = useState({ FUTURES: [], FX: [] });
  const inputs = useRef([]);

  useEffect(() => {
    (async () => {
      try {
        const [s, sym] = await Promise.all([api.get("/settings"), api.get("/market/symbols")]);
        setSettings(s.data);
        setMode(s.data.mode || "Scalping");
        setRisk(s.data.risk || "2%");
        setRr(s.data.rr || "1:2");
        setTpLevel(s.data.tpLevel || "TP3");
        setLeverage(s.data.leverage || 20);
        setLotSize(s.data.lotSize || "0.01");
        setSymbols(sym.data);
      } catch {
        /* ignore */
      }
    })();
  }, []);

  const tfs = MODE_TFS[mode] || MODE_TFS.Scalping;
  const allUploaded = useMemo(() => files.every(Boolean), [files]);
  const canSubmit = dataMode === "upload" ? allUploaded && pair.trim() : Boolean(pair.trim());

  const pickFile = (i, e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    if (!OK_TYPES.includes(f.type)) {
      setError(`Format ${f.type || "tidak dikenal"} tidak didukung. Gunakan PNG / JPEG / WEBP.`);
      return;
    }
    if (f.size > MAX_BYTES) {
      setError("Ukuran file maksimal 6MB.");
      return;
    }
    setError("");
    const nf = [...files];
    nf[i] = f;
    setFiles(nf);
    const np = [...previews];
    np[i] = URL.createObjectURL(f);
    setPreviews(np);
  };

  const clearFile = (i) => {
    const nf = [...files];
    nf[i] = null;
    setFiles(nf);
    const np = [...previews];
    np[i] = null;
    setPreviews(np);
  };

  const submit = async () => {
    setError("");
    setLoading(true);
    try {
      let res;
      if (dataMode === "live") {
        res = await api.post("/analyses/live", {
          market,
          pair,
          overrides: { mode, risk, rr, tpLevel, leverage: Number(leverage), lotSize },
        });
      } else {
        const fd = new FormData();
        fd.append("market", market);
        fd.append("pair", pair);
        fd.append("mode", mode);
        fd.append("risk", risk);
        fd.append("rr", rr);
        fd.append("tpLevel", tpLevel);
        fd.append("leverage", String(leverage));
        fd.append("lotSize", lotSize);
        files.forEach((f) => fd.append("files", f));
        res = await api.post("/analyses/upload", fd, {
          headers: { "Content-Type": "multipart/form-data" },
        });
      }
      navigate(`/result/${res.data.analysis_id}`);
    } catch (e) {
      setError(e?.response?.data?.detail || "Gagal membuat setup. Coba lagi.");
    } finally {
      setLoading(false);
    }
  };

  const accent = market === "FUTURES" ? "border-l-term-amber" : "border-l-term-cyan";

  return (
    <div className="max-w-[1500px] mx-auto grid xl:grid-cols-[minmax(0,420px)_1fr] gap-6">
      <div className="space-y-4">
        <div>
          <h1 className="font-display font-black text-2xl tracking-tight text-white">AI TRADING SETUP</h1>
          <p className="label mt-1">GENERATE SETUP TERSTRUKTUR · TANPA EKSEKUSI ORDER</p>
        </div>

        <div className="panel p-1 grid grid-cols-2 gap-1" data-testid="market-selector">
          {["FUTURES", "FX"].map((m) => (
            <button
              key={m}
              data-testid={`market-${m.toLowerCase()}-btn`}
              onClick={() => setMarket(m)}
              className={`py-3 text-[10px] font-bold tracking-[0.16em] border transition-colors ${
                market === m
                  ? m === "FUTURES"
                    ? "border-term-amber/50 bg-term-amber/10 text-term-amber"
                    : "border-term-cyan/50 bg-term-cyan/10 text-term-cyan"
                  : "border-transparent text-[#6f7885] hover:text-white"
              }`}
            >
              {m === "FUTURES" ? "CRYPTO FUTURES" : "FOREX (FX)"}
            </button>
          ))}
        </div>

        <div className="panel p-1 grid grid-cols-2 gap-1" data-testid="datamode-selector">
          {[
            ["live", "LIVE DATA", Radio],
            ["upload", "UPLOAD CHART", ImageIcon],
          ].map(([k, label, Icon]) => (
            <button
              key={k}
              data-testid={`datamode-${k}-btn`}
              onClick={() => setDataMode(k)}
              className={`py-3 text-[10px] font-bold tracking-[0.16em] border flex items-center justify-center gap-2 transition-colors ${
                dataMode === k
                  ? "border-term-amber/50 bg-term-amber/10 text-term-amber"
                  : "border-transparent text-[#6f7885] hover:text-white"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {label}
            </button>
          ))}
        </div>

        <div className="panel p-5 space-y-5">
          <div>
            <div className="label mb-2">INSTRUMEN {market}</div>
            <input
              data-testid="pair-input"
              className="term-input font-display font-black text-lg tracking-widest uppercase"
              value={pair}
              onChange={(e) => setPair(e.target.value.toUpperCase())}
              placeholder={market === "FUTURES" ? "BTCUSDT" : "XAU/USD"}
            />
            <div className="flex flex-wrap gap-1.5 mt-3">
              {(symbols[market] || []).slice(0, 8).map((s) => (
                <button
                  key={s}
                  onClick={() => setPair(s)}
                  className="px-2 py-1 text-[10px] border border-term-line text-[#8b949e] hover:border-term-amber hover:text-term-amber transition-colors"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          <div className="hairline pt-4">
            <div className="label mb-2">MODE TRADING</div>
            <div className="grid grid-cols-3 gap-1.5">
              {MODES.map((m) => (
                <button
                  key={m}
                  data-testid={`mode-${m.toLowerCase()}-btn`}
                  onClick={() => setMode(m)}
                  className={`py-2.5 text-[10px] font-bold tracking-widest border transition-colors ${
                    mode === m
                      ? "border-term-amber bg-term-amber/10 text-term-amber"
                      : "border-term-line text-[#6f7885] hover:text-white"
                  }`}
                >
                  {m.toUpperCase()}
                </button>
              ))}
            </div>
            <div className="mt-3 px-3 py-2.5 border border-term-amber/30 bg-term-amber/5" data-testid="pips-target">
              <div className="label text-term-amber">TARGET PIPS MODE {mode.toUpperCase()}</div>
              <div className="text-sm font-display font-black text-white mt-1">{PIPS_TARGET[mode]}</div>
              <div className="label mt-1 text-[#6f7885]">TIMEFRAME: {tfs.join(" · ")}</div>
            </div>
          </div>

          <div className="hairline pt-4 grid grid-cols-2 gap-3">
            <div>
              <div className="label mb-2">RISK / TRADE</div>
              <select className="term-input text-xs" data-testid="risk-select" value={risk} onChange={(e) => setRisk(e.target.value)}>
                {RISK_OPTIONS.map((r) => <option key={r}>{r}</option>)}
              </select>
            </div>
            <div>
              <div className="label mb-2">TARGET R:R</div>
              <select className="term-input text-xs" data-testid="rr-select" value={rr} onChange={(e) => setRr(e.target.value)}>
                {RR_RATIOS.map((r) => <option key={r}>{r}</option>)}
              </select>
            </div>
            <div>
              <div className="label mb-2">LEVEL TP</div>
              <select className="term-input text-xs" data-testid="tp-select" value={tpLevel} onChange={(e) => setTpLevel(e.target.value)}>
                {TP_LEVELS.map((r) => <option key={r}>{r}</option>)}
              </select>
            </div>
            <div>
              {market === "FUTURES" ? (
                <>
                  <div className="label mb-2">LEVERAGE · {leverage}x</div>
                  <input
                    data-testid="leverage-range"
                    type="range"
                    min="1"
                    max="125"
                    value={leverage}
                    onChange={(e) => setLeverage(e.target.value)}
                    className="w-full accent-[#ffb000]"
                  />
                </>
              ) : (
                <>
                  <div className="label mb-2">LOT SIZE</div>
                  <select className="term-input text-xs" data-testid="lot-select" value={lotSize} onChange={(e) => setLotSize(e.target.value)}>
                    {LOT_SIZES.map((r) => <option key={r}>{r}</option>)}
                  </select>
                </>
              )}
            </div>
          </div>

          <div className="hairline pt-4">
            <div className="label mb-2">PERSONA &amp; METODE AKTIF</div>
            <div className="text-xs text-white font-semibold">{settings?.aiPersona || "-"}</div>
            <div className="text-[11px] text-[#8b949e] mt-1 leading-relaxed">
              {(settings?.methods || []).join(" · ") || "-"}
            </div>
            <button
              onClick={() => navigate("/settings")}
              className="label text-term-amber mt-2 hover:underline"
            >
              UBAH DI MENU ATUR →
            </button>
          </div>
        </div>

        {dataMode === "upload" ? (
          <div className="panel p-5" data-testid="upload-panel">
            <div className="label mb-3">UNGGAH 3 SCREENSHOT TIMEFRAME</div>
            <div className="grid grid-cols-3 gap-2">
              {[0, 1, 2].map((i) => (
                <div key={i} className="relative aspect-[4/3]">
                  {previews[i] ? (
                    <div className="w-full h-full border border-term-buy/50 overflow-hidden relative group">
                      <img src={previews[i]} alt="" className="w-full h-full object-cover" />
                      <div className="absolute top-1 left-1 px-1.5 py-0.5 bg-term-bg/90 text-[9px] font-bold text-term-buy">
                        {tfs[i]}
                      </div>
                      <button
                        onClick={() => clearFile(i)}
                        className="absolute top-1 right-1 p-1 bg-term-bg/90 text-term-sell"
                        data-testid={`clear-file-${i}`}
                      >
                        <X className="w-3 h-3" />
                      </button>
                      <div className="absolute bottom-1 right-1 p-1 bg-term-buy text-term-bg">
                        <Check className="w-3 h-3" />
                      </div>
                    </div>
                  ) : (
                    <label className="w-full h-full border border-dashed border-term-line hover:border-term-amber bg-term-bg flex flex-col items-center justify-center cursor-pointer transition-colors">
                      <input
                        ref={(el) => (inputs.current[i] = el)}
                        data-testid={`file-input-${i}`}
                        type="file"
                        accept="image/png,image/jpeg,image/webp"
                        className="hidden"
                        onChange={(e) => pickFile(i, e)}
                      />
                      <Upload className="w-4 h-4 text-[#4e565f] mb-1.5" />
                      <span className="label">UNGGAH</span>
                      <span className="font-display font-black text-sm text-white mt-0.5">{tfs[i]}</span>
                    </label>
                  )}
                </div>
              ))}
            </div>
            <div className="label mt-3 leading-relaxed text-[#6f7885]">
              PNG / JPEG / WEBP · MAKS 6MB PER FILE
            </div>
          </div>
        ) : (
          <div className="panel p-5" data-testid="live-panel">
            <div className="label mb-3">MULTI-TIMEFRAME SCAN (LIVE)</div>
            <div className="grid grid-cols-3 gap-2">
              {tfs.map((tf, i) => (
                <div key={tf} className="bg-term-bg border border-term-line px-3 py-3 text-center">
                  <div className="label">{["LTF ENTRY", "MTF CONFIRM", "HTF TREND"][i]}</div>
                  <div className="font-display font-black text-lg text-term-buy mt-1">{tf}</div>
                </div>
              ))}
            </div>
            <p className="text-[11px] text-[#8b949e] mt-3 leading-relaxed">
              Sistem memindai ketiga timeframe via {market === "FUTURES" ? "Binance (fallback Bitget)" : "TwelveData"},
              menghitung EMA/RSI/ATR/MACD, dan mengambil konteks Sosovalue (on-chain &amp; ETF flow) untuk
              crypto maupun forex.
            </p>
          </div>
        )}

        {error && (
          <div className="panel border border-term-sell/40 bg-term-sell/5 p-4 flex items-start gap-3" data-testid="error-msg">
            <AlertCircle className="w-4 h-4 text-term-sell shrink-0 mt-0.5" />
            <span className="text-xs text-term-sell">{error}</span>
          </div>
        )}

        <button
          data-testid="generate-btn"
          disabled={!canSubmit || loading}
          onClick={submit}
          className="btn-amber w-full py-4 text-xs flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" /> MEMPROSES AI...
            </>
          ) : (
            <>
              <Play className="w-4 h-4 fill-current" /> BUAT SETUP {dataMode === "live" ? "(LIVE)" : "(CHART)"}
            </>
          )}
        </button>

        {loading && (
          <div className="panel p-4 relative overflow-hidden" data-testid="ai-loading">
            <div className="absolute left-0 w-full h-[2px] bg-term-amber/70 animate-scan" />
            <div className="label text-term-amber mb-2">PIPELINE AI</div>
            <div className="space-y-1 text-[11px] text-[#8b949e]">
              <div className="flex items-center gap-2"><ScanLine className="w-3 h-3 text-term-amber" /> Mengambil data provider &amp; menghitung indikator</div>
              <div className="flex items-center gap-2"><ScanLine className="w-3 h-3 text-term-amber" /> Menyusun konteks persona &amp; metode</div>
              <div className="flex items-center gap-2"><ScanLine className="w-3 h-3 text-term-amber" /> Generate setup + verifikasi sekunder</div>
            </div>
          </div>
        )}

        <div className="label leading-relaxed text-[#5b636e]">
          DISCLAIMER: SKOR PROBABILITAS DAN LEVEL SL/TP ADALAH ESTIMASI MODEL AI.
          BUKAN NASIHAT KEUANGAN. KEPUTUSAN AKHIR MILIK ANDA.
        </div>
      </div>

      <div className="space-y-4">
        <TVChart symbol={pair || (market === "FUTURES" ? "BTCUSDT" : "XAU/USD")} market={market} />
        <div className={`panel p-5 border-l-2 ${accent}`}>
          <div className="label mb-3">RINGKASAN PARAMETER</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-[11px]">
            {[
              ["MARKET", market],
              ["PAIR", pair || "-"],
              ["MODE", mode],
              ["TARGET", PIPS_TARGET[mode]],
              ["RISK", risk],
              ["R:R", rr],
              ["TP", tpLevel],
              [market === "FUTURES" ? "LEVERAGE" : "LOT", market === "FUTURES" ? `${leverage}x` : lotSize],
            ].map(([k, v]) => (
              <div key={k} className="bg-term-bg border border-term-line px-3 py-2">
                <div className="label mb-1">{k}</div>
                <div className="text-white font-semibold">{v}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
