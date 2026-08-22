import React, { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import SignalBadge from "@/components/SignalBadge";
import Confidence from "@/components/Confidence";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { Send, MessageSquare } from "lucide-react";
import EconomicCalendar from "@/components/EconomicCalendar";

const CATS = [
  { k: "macro", l: "MACRO" },
  { k: "geopolitics", l: "GEOPOLITICS" },
  { k: "finance", l: "FINANCE" },
  { k: "sentiment", l: "SENTIMENT" },
];

export default function Prediction() {
  const [question, setQuestion] = useState("");
  const [category, setCategory] = useState("macro");
  const [busy, setBusy] = useState(false);
  const [current, setCurrent] = useState(null);
  const [history, setHistory] = useState([]);

  const loadHistory = async () => {
    try {
      const r = await api.get("/predictions", { params: { limit: 20 } });
      setHistory(r.data.items || []);
    } catch {}
  };
  useEffect(() => { loadHistory(); }, []);

  const submit = async () => {
    if (!question.trim()) { toast.error("Enter a question"); return; }
    setBusy(true);
    try {
      const r = await api.post("/predictions", { question, category });
      setCurrent(r.data);
      setQuestion("");
      loadHistory();
    } catch (e) {
      toast.error("Prediction failed", { description: e?.response?.data?.detail || e.message });
    } finally { setBusy(false); }
  };

  return (
    <AppShell title="Prediction · News Analysis" subtitle="PREDICT.QUERY">
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-12 lg:col-span-8 space-y-3">
          <Panel title="QUERY">
            <div className="p-3 space-y-3">
              <div>
                <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">CATEGORY</div>
                <div className="grid grid-cols-4 gap-1" data-testid="prediction-categories">
                  {CATS.map((c) => (
                    <button
                      key={c.k}
                      data-testid={`cat-${c.k}`}
                      onClick={() => setCategory(c.k)}
                      className={`py-1.5 font-mono text-[10px] tracking-widest border ${category === c.k ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400 hover:border-zinc-500"}`}
                    >{c.l}</button>
                  ))}
                </div>
              </div>
              <textarea
                data-testid="prediction-question"
                value={question} onChange={(e) => setQuestion(e.target.value)}
                rows={4}
                placeholder="e.g. What is the likely BTC reaction if the Fed pauses rate cuts?"
                className="w-full bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-2 rounded-none focus:border-[#FFB000] focus:outline-none"
              />
              <button
                data-testid="btn-submit-prediction"
                onClick={submit} disabled={busy}
                className="w-full bg-[#FFB000] text-black hover:bg-[#D4AF37] py-2.5 font-mono text-xs tracking-[0.3em] font-bold flex items-center justify-center gap-2 disabled:opacity-60"
              >
                <Send className="w-4 h-4" />
                {busy ? "ANALYZING…" : "ANALYZE"}
              </button>
            </div>
          </Panel>

          {busy && (
            <Panel title="AI PIPELINE">
              <div className="p-3 font-mono text-[11px] text-zinc-400 space-y-1">
                <div className="type-line">&gt; PARSING QUERY CONTEXT ({category.toUpperCase()})…</div>
                <div className="type-line" style={{ animationDelay: "1.2s" }}>&gt; SCANNING MARKET IMPACT VECTORS…</div>
                <div className="cursor-blink text-[#FFB000]">&gt; </div>
              </div>
            </Panel>
          )}

          {current && <PredictionCard rec={current} highlight />}

          <div className="space-y-2">
            <div className="font-mono text-[10px] text-zinc-500 tracking-widest px-1">PREVIOUS ANALYSES</div>
            {(() => {
              const previous = current
                ? history.filter((x) => x.prediction_id !== current.prediction_id)
                : history;
              if (previous.length === 0) {
                return <div className="panel p-8 text-center font-mono text-xs text-zinc-500">NO PRIOR PREDICTIONS</div>;
              }
              return previous.map((r) => <PredictionCard key={r.prediction_id} rec={r} />);
            })()}
          </div>
        </div>

        <div className="col-span-12 lg:col-span-4">
          <Panel title="ECONOMIC CALENDAR" right={<span className="text-zinc-600">TRADINGVIEW</span>}>
            <div className="p-1 bg-[#0A0A0A]">
              <EconomicCalendar height={520} />
            </div>
          </Panel>

          <div className="mt-3">
            <Panel title="ABOUT PREDICTION">
              <div className="p-3 text-xs text-zinc-400 leading-relaxed space-y-2">
                <p>ApexQuant queries Gemini with your question, categorized for context. Structured JSON output includes summary, market impact, sentiment, scenarios (base/bull/bear), and confidence.</p>
                <p className="font-mono text-[10px] text-zinc-600 border-t border-[#222] pt-2">NOT FINANCIAL ADVICE. ANALYTICAL OPINION ONLY.</p>
              </div>
            </Panel>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

function PredictionCard({ rec, highlight }) {
  const r = rec.result || {};
  return (
    <div className={`panel ${highlight ? "glow-amber" : ""}`} data-testid={`prediction-card-${rec.prediction_id}`}>
      <div className="panel-header">
        <span className="flex items-center gap-2"><MessageSquare className="w-3 h-3" /> {rec.category.toUpperCase()}</span>
        <span className="text-zinc-600">{rec.created_at?.slice(0, 19).replace("T", " ")}</span>
      </div>
      <div className="p-3 space-y-3">
        <div className="text-sm text-zinc-100 font-medium">{rec.question}</div>
        <div className="flex items-center gap-3 flex-wrap">
          <SignalBadge signal={r.sentiment} />
          <div className="flex-1 min-w-[140px]"><Confidence value={r.confidence} /></div>
        </div>
        <div>
          <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">SUMMARY</div>
          <div className="text-sm text-zinc-300 leading-relaxed">{r.summary}</div>
        </div>
        <div>
          <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">MARKET IMPACT</div>
          <div className="text-sm text-zinc-300 leading-relaxed">{r.market_impact}</div>
        </div>
        {r.relevant_assets?.length > 0 && (
          <div>
            <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">RELEVANT ASSETS</div>
            <div className="flex flex-wrap gap-1">
              {r.relevant_assets.map((a, i) => (
                <span key={i} className="px-2 py-0.5 border border-[#333] text-zinc-300 font-mono text-[10px]">{a}</span>
              ))}
            </div>
          </div>
        )}
        {r.scenarios?.length > 0 && (
          <div>
            <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">SCENARIOS</div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              {r.scenarios.map((s, i) => (
                <div key={i} className="border border-[#222] p-2">
                  <div className="flex items-center justify-between">
                    <div className="font-mono text-[11px] text-[#FFB000]">{s.name}</div>
                    <div className="font-mono text-xs text-zinc-300">{s.probability}%</div>
                  </div>
                  <div className="text-[11px] text-zinc-400 mt-1 leading-snug">{s.description}</div>
                </div>
              ))}
            </div>
          </div>
        )}
        <div className="text-[10px] font-mono text-zinc-600 border-t border-[#222] pt-2">{r.risk_disclaimer}</div>
      </div>
    </div>
  );
}
