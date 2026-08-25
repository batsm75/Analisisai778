import React, { useEffect, useState } from "react";
import { Globe, Loader2, Send, Trash2, TrendingUp, TrendingDown, Minus, AlertTriangle, CalendarDays } from "lucide-react";
import api from "../lib/api";
import { PREDICT_CATEGORIES } from "../data/constants";
import { TVCalendar } from "../components/TradingView";

const sentimentTone = (s) => {
  const v = (s || "").toUpperCase();
  if (v === "BULLISH") return { c: "text-term-buy", b: "border-term-buy/50 bg-term-buy/10", Icon: TrendingUp };
  if (v === "BEARISH") return { c: "text-term-sell", b: "border-term-sell/50 bg-term-sell/10", Icon: TrendingDown };
  return { c: "text-term-gold", b: "border-term-gold/50 bg-term-gold/10", Icon: Minus };
};

function PredictionCard({ item, onDelete }) {
  const r = item.result || {};
  const t = sentimentTone(r.sentiment);
  const df = r.direction_forecast || {};
  return (
    <div className="panel p-5 space-y-4 animate-rise" data-testid="prediction-card">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="label mb-1">{item.category} · {new Date(item.created_at).toLocaleString("id-ID")}</div>
          <div className="text-sm text-white font-semibold leading-snug">{item.question}</div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <span className={`px-2 py-1 text-[9px] font-bold tracking-widest border ${t.b} ${t.c}`}>
            {(r.sentiment || "NEUTRAL").toUpperCase()}
          </span>
          <button onClick={() => onDelete(item.prediction_id)} className="text-[#4e565f] hover:text-term-sell transition-colors">
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="flex-1 h-1.5 bg-term-bg border border-term-line">
          <div className="h-full bg-term-amber" style={{ width: `${Math.min(100, Number(r.confidence || 0))}%` }} />
        </div>
        <span className="label text-term-amber">CONFIDENCE {r.confidence ?? 0}%</span>
      </div>

      <div className="border-l-2 border-l-term-amber pl-4">
        <div className="label mb-1.5">RINGKASAN</div>
        <div className="text-[13px] text-[#c3ccd6] leading-relaxed whitespace-pre-line">{r.summary}</div>
      </div>

      <div className="border-l-2 border-l-term-cyan pl-4">
        <div className="label mb-1.5">DAMPAK PASAR</div>
        <div className="text-[13px] text-[#c3ccd6] leading-relaxed whitespace-pre-line">{r.market_impact}</div>
      </div>

      {Array.isArray(r.relevant_assets) && r.relevant_assets.length > 0 && (
        <div>
          <div className="label mb-2">ASET TERKAIT</div>
          <div className="grid sm:grid-cols-2 gap-2">
            {r.relevant_assets.map((a, i) => {
              const at = sentimentTone(a.direction);
              return (
                <div key={i} className={`border px-3 py-2 ${at.b}`}>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-white">{a.symbol}</span>
                    <span className={`text-[9px] font-bold tracking-widest ${at.c}`}>{a.direction}</span>
                  </div>
                  <div className="text-[11px] text-[#a8b2bd] mt-1 leading-relaxed">{a.impact}</div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {Array.isArray(r.scenarios) && r.scenarios.length > 0 && (
        <div>
          <div className="label mb-2">SKENARIO</div>
          <div className="space-y-2">
            {r.scenarios.map((s, i) => (
              <div key={i} className="bg-term-bg border border-term-line px-3 py-2.5">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-bold text-white">{s.name}</span>
                  <span className="label text-term-amber">{s.probability}</span>
                </div>
                <div className="text-[11px] text-[#a8b2bd] leading-relaxed">{s.description}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="border border-term-amber/40 bg-term-amber/5 p-4" data-testid="direction-forecast">
        <div className="flex items-center gap-2 mb-2">
          <t.Icon className={`w-4 h-4 ${t.c}`} />
          <span className="label text-term-amber">PREDIKSI ARAH PERGERAKAN</span>
        </div>
        <div className="flex flex-wrap items-baseline gap-3 mb-2">
          <span className="font-display font-black text-2xl text-white">{df.direction || "-"}</span>
          <span className="label">HORIZON: {df.horizon || "-"}</span>
        </div>
        <div className="text-[13px] text-[#c3ccd6] leading-relaxed whitespace-pre-line">{df.narrative}</div>
        {df.key_levels && (
          <div className="mt-2 label">
            LEVEL KUNCI: <span className="text-white">{df.key_levels}</span>
          </div>
        )}
        {df.warning && (
          <div className="mt-3 flex items-start gap-2 border-t border-term-line pt-3">
            <AlertTriangle className="w-4 h-4 text-term-sell shrink-0 mt-0.5" />
            <div className="text-[12px] text-term-sell leading-relaxed">{df.warning}</div>
          </div>
        )}
      </div>

      <div className="label leading-relaxed text-[#6f7885] border-t border-term-line pt-3">
        {item.data_sources && (
          <div className="mb-2 flex flex-wrap gap-1.5" data-testid="prediction-sources">
            <span className="px-2 py-0.5 border border-term-cyan/40 text-term-cyan">
              DATA LIVE: {(item.data_sources.instruments || []).join(" · ") || "-"}
            </span>
            <span
              className={`px-2 py-0.5 border ${
                item.data_sources.sosovalue
                  ? "border-term-buy/40 text-term-buy"
                  : "border-term-line text-[#6f7885]"
              }`}
            >
              SOSOVALUE {item.data_sources.sosovalue ? "AKTIF" : "N/A"}
            </span>
          </div>
        )}
        {r.risk_disclaimer || "OUTPUT INI BUKAN NASIHAT KEUANGAN."}
      </div>
    </div>
  );
}

export default function Prediction() {
  const [question, setQuestion] = useState("");
  const [category, setCategory] = useState(PREDICT_CATEGORIES[0]);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("prediction");

  const load = async () => {
    try {
      const res = await api.get("/predictions");
      setItems(res.data.items || []);
    } catch {
      /* ignore */
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async () => {
    if (!question.trim()) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.post("/predictions", { question, category });
      setItems([res.data, ...items]);
      setQuestion("");
    } catch (e) {
      setError(e?.response?.data?.detail || "Gagal menghasilkan prediksi.");
    } finally {
      setLoading(false);
    }
  };

  const remove = async (id) => {
    await api.delete(`/predictions/${id}`);
    setItems(items.filter((i) => i.prediction_id !== id));
  };

  return (
    <div className="max-w-[1200px] mx-auto space-y-5">
      <div>
        <h1 className="font-display font-black text-2xl tracking-tight text-white">PREDIKSI &amp; NEWS ANALYSIS</h1>
        <p className="label mt-1">MAKRO · GEOPOLITIK · FINANCE · SENTIMEN PASAR</p>
      </div>

      <div className="panel p-1 grid grid-cols-2 gap-1 max-w-md">
        {[
          ["prediction", "PREDIKSI AI", Globe],
          ["calendar", "KALENDER EKONOMI", CalendarDays],
        ].map(([k, label, Icon]) => (
          <button
            key={k}
            data-testid={`predtab-${k}`}
            onClick={() => setTab(k)}
            className={`py-3 text-[10px] font-bold tracking-[0.16em] border flex items-center justify-center gap-2 transition-colors ${
              tab === k ? "border-term-amber/50 bg-term-amber/10 text-term-amber" : "border-transparent text-[#6f7885] hover:text-white"
            }`}
          >
            <Icon className="w-3.5 h-3.5" /> {label}
          </button>
        ))}
      </div>

      {tab === "calendar" ? (
        <TVCalendar />
      ) : (
        <>
          <div className="panel p-5 space-y-4">
            <div>
              <div className="label mb-2">KATEGORI ANALISIS</div>
              <div className="flex flex-wrap gap-1.5">
                {PREDICT_CATEGORIES.map((c) => (
                  <button
                    key={c}
                    data-testid={`category-${c.split(" ")[0].toLowerCase()}`}
                    onClick={() => setCategory(c)}
                    className={`px-3 py-2 text-[10px] font-bold tracking-widest border transition-colors ${
                      category === c
                        ? "border-term-amber bg-term-amber/10 text-term-amber"
                        : "border-term-line text-[#6f7885] hover:text-white"
                    }`}
                  >
                    {c.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <div className="label mb-2">PERTANYAAN ANDA</div>
              <textarea
                data-testid="prediction-input"
                rows={3}
                className="term-input text-xs resize-none"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Contoh: Bagaimana dampak data CPI AS bulan ini terhadap XAUUSD dan BTC?"
              />
            </div>
            {error && <div className="text-xs text-term-sell" data-testid="prediction-error">{error}</div>}
            <button
              data-testid="prediction-submit"
              disabled={loading || !question.trim()}
              onClick={submit}
              className="btn-amber px-6 py-3 text-xs flex items-center gap-2"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              {loading ? "MENGANALISIS..." : "ANALISIS SEKARANG"}
            </button>
          </div>

          {items.length === 0 ? (
            <div className="panel p-12 text-center" data-testid="prediction-empty">
              <Globe className="w-10 h-10 text-[#333a44] mx-auto mb-4" />
              <div className="label mb-2">BELUM ADA PREDIKSI</div>
              <p className="text-xs text-[#6f7885] max-w-sm mx-auto leading-relaxed">
                Ajukan pertanyaan tentang makroekonomi, geopolitik, atau sentimen pasar untuk
                mendapatkan analisis terstruktur beserta prediksi arah pergerakan.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {items.map((it) => (
                <PredictionCard key={it.prediction_id} item={it} onDelete={remove} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
