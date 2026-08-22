import React, { useEffect, useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import SignalBadge from "@/components/SignalBadge";
import Confidence from "@/components/Confidence";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { ArrowLeft, CheckCircle2, XCircle, Minus, Clock, Save } from "lucide-react";
import TradingViewChart from "@/components/TradingViewChart";
import ChartImage from "@/components/ChartImage";

export default function Result() {
  const { id } = useParams();
  const nav = useNavigate();
  const [data, setData] = useState(null);
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const r = await api.get(`/analyses/${id}`);
        setData(r.data);
        setNotes(r.data.notes || "");
      } catch (e) {
        toast.error("Not found");
        nav("/history");
      }
    })();
  }, [id, nav]);

  const setStatus = async (status) => {
    setSaving(true);
    try {
      const r = await api.patch(`/analyses/${id}/status`, { status, notes });
      setData(r.data);
      toast.success(`Marked ${status}`);
    } catch (e) {
      toast.error("Update failed");
    } finally { setSaving(false); }
  };

  const runPostmortem = async () => {
    setSaving(true);
    try {
      const r = await api.post(`/analyses/${id}/evaluate-loss`);
      setData(r.data);
      toast.success("Post-mortem generated");
    } catch (e) {
      toast.error("Post-mortem failed");
    } finally { setSaving(false); }
  };

  if (!data) {
    return (
      <AppShell title="Loading" subtitle="RESULT">
        <div className="panel p-12 text-center font-mono text-xs text-zinc-500 cursor-blink">FETCHING SETUP</div>
      </AppShell>
    );
  }

  const s = data.setup;
  const bias = s.bias;
  const biasColor = bias === "BUY" ? "text-[#00FF41]" : bias === "SELL" ? "text-[#FF003C]" : "text-zinc-400";

  return (
    <AppShell
      title={`${data.pair} · ${data.mode.toUpperCase()}`}
      subtitle={`SETUP.${data.source.toUpperCase()} / ${data.market.toUpperCase()}`}
      right={
        <Link to="/history" className="border border-[#333] hover:border-[#FFB000] hover:text-[#FFB000] text-zinc-400 px-3 py-1.5 font-mono text-[10px] tracking-widest flex items-center gap-2">
          <ArrowLeft className="w-3 h-3" /> HISTORY
        </Link>
      }
    >
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-12 lg:col-span-8 space-y-3">
          <Panel title={`BIAS · ${data.pair}`}>
            <div className="p-4 grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div>
                <div className="font-mono text-[10px] tracking-widest text-zinc-500">DIRECTION</div>
                <div className={`text-3xl font-black font-mono ${biasColor}`} data-testid="bias-value">{bias}</div>
              </div>
              <div>
                <div className="font-mono text-[10px] tracking-widest text-zinc-500">R:R</div>
                <div className="text-2xl font-bold font-mono text-zinc-100">{Number(s.risk_reward).toFixed(2)}</div>
              </div>
              <div>
                <div className="font-mono text-[10px] tracking-widest text-zinc-500">CONFIDENCE</div>
                <div className="text-2xl font-bold font-mono text-[#FFB000]">{s.confidence}%</div>
                <Confidence value={s.confidence} className="mt-1" />
              </div>
              <div>
                <div className="font-mono text-[10px] tracking-widest text-zinc-500">STATUS</div>
                <div className="mt-1"><SignalBadge signal={data.trade_status} size="md" /></div>
              </div>
            </div>
          </Panel>

          <Panel title={`LIVE CHART · ${data.pair} (TRADINGVIEW)`}>
            <div className="p-1 bg-[#0A0A0A]">
              <TradingViewChart market={data.market} pair={data.pair} interval={data.mode === "Scalping" ? "15" : data.mode === "Swing" ? "240" : "60"} height={440} />
            </div>
          </Panel>

          {data.chart_paths && data.chart_paths.length > 0 && (
            <Panel title="UPLOADED CHART REFERENCES">
              <div className="p-3 grid grid-cols-1 sm:grid-cols-3 gap-2" data-testid="uploaded-charts">
                {data.chart_paths.map((p, i) => (
                  <ChartImage key={i} path={p} alt={`chart-${i + 1}`} className="w-full aspect-video object-cover border border-[#222]" />
                ))}
              </div>
            </Panel>
          )}

          <Panel title="ENTRY / STOP / TARGETS">
            <div className="p-3">
              <table className="w-full font-mono text-xs">
                <thead>
                  <tr className="text-zinc-500 uppercase text-[10px] tracking-widest">
                    <th className="text-left py-1 border-b border-[#222]">Level</th>
                    <th className="text-right py-1 border-b border-[#222]">Price</th>
                    <th className="text-right py-1 border-b border-[#222]">Close %</th>
                  </tr>
                </thead>
                <tbody className="tabular">
                  <tr className="border-b border-[#222]">
                    <td className="py-1.5 text-[#FFB000]">ENTRY ZONE</td>
                    <td className="text-right text-zinc-100">{s.entry_zone[0]} — {s.entry_zone[1]}</td>
                    <td className="text-right text-zinc-500">—</td>
                  </tr>
                  <tr className="border-b border-[#222]">
                    <td className="py-1.5 text-[#FF003C]">STOP LOSS</td>
                    <td className="text-right text-[#FF003C]">{s.stop_loss}</td>
                    <td className="text-right text-zinc-500">100</td>
                  </tr>
                  {s.take_profits.map((tp) => (
                    <tr key={tp.level} className="border-b border-[#222]">
                      <td className="py-1.5 text-[#00FF41]">TAKE PROFIT {tp.level}</td>
                      <td className="text-right text-[#00FF41]">{tp.price}</td>
                      <td className="text-right text-zinc-400">{tp.percent_close ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          <Panel title="MARKET STRUCTURE">
            <div className="p-3 text-sm text-zinc-300 leading-relaxed">{s.market_structure}</div>
          </Panel>
          <Panel title="TECHNICAL REASONING">
            <div className="p-3 text-sm text-zinc-300 leading-relaxed whitespace-pre-wrap">{s.technical_reasoning}</div>
          </Panel>
          <Panel title="FUNDAMENTAL CONTEXT">
            <div className="p-3 text-sm text-zinc-300 leading-relaxed whitespace-pre-wrap">{s.fundamental_context}</div>
          </Panel>
          <Panel title="INVALIDATION">
            <div className="p-3 text-sm text-[#FF003C]/90 leading-relaxed whitespace-pre-wrap">{s.invalidation}</div>
          </Panel>
          {s.verification_notes && (
            <Panel title="DEEPSEEK VERIFICATION">
              <div className="p-3 text-sm text-zinc-400 leading-relaxed whitespace-pre-wrap font-mono">{s.verification_notes}</div>
            </Panel>
          )}
          {data.loss_postmortem && (
            <Panel title="LOSS POST-MORTEM">
              <pre className="p-3 text-xs text-zinc-300 font-mono whitespace-pre-wrap">{data.loss_postmortem}</pre>
            </Panel>
          )}
          <div className="text-[10px] font-mono text-zinc-600 leading-relaxed border border-[#222] p-3">
            RISK DISCLAIMER · {s.risk_warning}
          </div>
        </div>

        <div className="col-span-12 lg:col-span-4 space-y-3">
          <Panel title="STATUS UPDATE">
            <div className="p-3 grid grid-cols-2 gap-2">
              {[
                { s: "Win", i: CheckCircle2, c: "text-[#00FF41] border-[#00FF41]/50" },
                { s: "Loss", i: XCircle, c: "text-[#FF003C] border-[#FF003C]/50" },
                { s: "BreakEven", i: Minus, c: "text-[#FFB000] border-[#FFB000]/50" },
                { s: "Pending", i: Clock, c: "text-zinc-400 border-zinc-600" },
              ].map((it) => (
                <button
                  key={it.s}
                  data-testid={`status-${it.s}`}
                  onClick={() => setStatus(it.s)}
                  disabled={saving}
                  className={`border py-2 font-mono text-[10px] tracking-widest hover:bg-[#111] flex items-center justify-center gap-2 ${it.c} ${data.trade_status === it.s ? "bg-[#111]" : "bg-transparent"}`}
                >
                  <it.i className="w-3 h-3" /> {it.s.toUpperCase()}
                </button>
              ))}
            </div>
          </Panel>

          <Panel title="TRADER NOTES">
            <div className="p-3 space-y-2">
              <textarea
                data-testid="trade-notes"
                value={notes} onChange={(e) => setNotes(e.target.value)}
                rows={6} placeholder="What actually happened during this trade..."
                className="w-full bg-[#0A0A0A] border border-[#333] text-zinc-100 font-mono text-xs px-2 py-1.5 rounded-none focus:border-[#FFB000] focus:outline-none"
              />
              <button
                data-testid="save-notes"
                onClick={() => setStatus(data.trade_status)}
                disabled={saving}
                className="w-full border border-[#333] hover:border-[#FFB000] hover:text-[#FFB000] text-zinc-300 py-1.5 font-mono text-[10px] tracking-widest flex items-center justify-center gap-2"
              >
                <Save className="w-3 h-3" /> SAVE NOTES
              </button>
            </div>
          </Panel>

          {data.trade_status === "Loss" && !data.loss_postmortem && (
            <button
              data-testid="btn-postmortem"
              onClick={runPostmortem}
              disabled={saving}
              className="w-full bg-[#FF003C]/10 border border-[#FF003C] text-[#FF003C] py-2.5 font-mono text-[10px] tracking-[0.3em] font-bold hover:bg-[#FF003C]/20"
            >
              RUN LOSS POST-MORTEM
            </button>
          )}

          <Panel title="INPUTS">
            <pre className="p-3 text-[10px] text-zinc-500 font-mono whitespace-pre-wrap overflow-x-auto">
{JSON.stringify(data.inputs, null, 2)}
            </pre>
          </Panel>
        </div>
      </div>
    </AppShell>
  );
}
