import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AppShell from "@/components/AppShell";
import Panel from "@/components/Panel";
import SignalBadge from "@/components/SignalBadge";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { Trash2, Eye } from "lucide-react";

const STATUSES = ["ALL", "Win", "Loss", "BreakEven", "Pending"];
const LABEL = {
  ALL: "SEMUA", Win: "MENANG", Loss: "KALAH", BreakEven: "BREAKEVEN", Pending: "MENUNGGU",
  crypto: "CRYPTO", fx: "FOREX", Scalping: "SCALPING", Intraday: "INTRADAY", Swing: "SWING",
};

export default function History() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [stats, setStats] = useState(null);
  const [status, setStatus] = useState("ALL");
  const [market, setMarket] = useState("ALL");
  const [mode, setMode] = useState("ALL");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const params = { limit: 100 };
      if (status !== "ALL") params.status = status;
      if (market !== "ALL") params.market = market;
      if (mode !== "ALL") params.mode = mode;
      const r = await api.get("/history", { params });
      setItems(r.data.items || []);
      setTotal(r.data.total || 0);
    } catch (e) {
      toast.error("Gagal memuat riwayat");
    } finally { setLoading(false); }
  };
  const loadStats = async () => {
    try { const r = await api.get("/history/stats"); setStats(r.data); } catch {}
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, [status, market, mode]);
  useEffect(() => { loadStats(); }, [items.length]);

  const del = async (id) => {
    if (!window.confirm("Hapus analisis ini?")) return;
    try {
      await api.delete(`/history/${id}`);
      setItems((p) => p.filter((x) => x.analysis_id !== id));
      toast.success("Analisis dihapus");
    } catch { toast.error("Gagal menghapus"); }
  };

  return (
    <AppShell title="Riwayat · Jurnal Trading" subtitle="RIWAYAT.JURNAL">
      <div className="grid grid-cols-12 gap-3">
        <div className="col-span-12">
          <Panel title="STATISTIK PERFORMA">
            <div className="p-3 grid grid-cols-2 sm:grid-cols-5 gap-2">
              <StatCard label="TOTAL" v={stats?.total ?? 0} />
              <StatCard label="WIN RATE" v={`${stats?.win_rate ?? 0}%`} color="#00FF41" />
              <StatCard label="MENANG" v={stats?.win ?? 0} color="#00FF41" />
              <StatCard label="KALAH" v={stats?.loss ?? 0} color="#FF003C" />
              <StatCard label="MENUNGGU" v={stats?.pending ?? 0} color="#FFB000" />
            </div>
            {stats?.per_mode && (
              <div className="border-t border-[#222] px-3 py-2 grid grid-cols-3 gap-3">
                {Object.entries(stats.per_mode).map(([m, s]) => (
                  <div key={m} className="border border-[#222] p-2">
                    <div className="font-mono text-[10px] text-zinc-500 tracking-widest">{m.toUpperCase()}</div>
                    <div className="flex items-center justify-between mt-1">
                      <div className="font-mono text-xs text-zinc-300">{s.total} setup</div>
                      <div className="font-mono text-xs text-[#00FF41]">{s.win_rate}%</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </div>

        <div className="col-span-12">
          <Panel title="FILTER">
            <div className="p-3 flex flex-wrap gap-4">
              <FilterGroup label="STATUS" opts={STATUSES} v={status} setV={setStatus} tid="status" />
              <FilterGroup label="MARKET" opts={["ALL", "crypto", "fx"]} v={market} setV={setMarket} tid="market" />
              <FilterGroup label="MODE" opts={["ALL", "Scalping", "Intraday", "Swing"]} v={mode} setV={setMode} tid="mode" />
              <div className="ml-auto font-mono text-[11px] text-zinc-500 self-end">{total} HASIL</div>
            </div>
          </Panel>
        </div>

        <div className="col-span-12">
          <Panel title="DAFTAR ANALISIS">
            {loading ? (
              <div className="p-12 text-center font-mono text-xs text-zinc-500 cursor-blink">MEMUAT</div>
            ) : items.length === 0 ? (
              <div className="p-12 text-center font-mono text-xs text-zinc-500">BELUM ADA ANALISIS · <Link to="/analyze" className="text-[#FFB000] underline underline-offset-4">BUAT SEKARANG</Link></div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full font-mono text-xs" data-testid="history-table">
                  <thead>
                    <tr className="text-zinc-500 text-[10px] uppercase tracking-widest">
                      <th className="text-left py-2 px-3 border-b border-[#222]">Tanggal</th>
                      <th className="text-left py-2 px-3 border-b border-[#222]">Pair</th>
                      <th className="text-left py-2 px-3 border-b border-[#222]">Mode</th>
                      <th className="text-left py-2 px-3 border-b border-[#222]">Sumber</th>
                      <th className="text-left py-2 px-3 border-b border-[#222]">Bias</th>
                      <th className="text-right py-2 px-3 border-b border-[#222]">R:R</th>
                      <th className="text-right py-2 px-3 border-b border-[#222]">Conf</th>
                      <th className="text-left py-2 px-3 border-b border-[#222]">Status</th>
                      <th className="text-right py-2 px-3 border-b border-[#222]"> </th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((it) => (
                      <tr key={it.analysis_id} className="border-b border-[#222] hover:bg-[#111]" data-testid={`history-row-${it.analysis_id}`}>
                        <td className="py-1.5 px-3 text-zinc-500">{it.created_at?.slice(0, 16).replace("T", " ")}</td>
                        <td className="py-1.5 px-3 text-zinc-100 font-bold">{it.pair}</td>
                        <td className="py-1.5 px-3 text-zinc-400">{it.mode}</td>
                        <td className="py-1.5 px-3 text-zinc-500 uppercase">{it.source === "upload" ? "UNGGAH" : "LIVE"}</td>
                        <td className="py-1.5 px-3"><SignalBadge signal={it.setup?.bias} /></td>
                        <td className="py-1.5 px-3 text-right text-zinc-200 tabular">{Number(it.setup?.risk_reward || 0).toFixed(2)}</td>
                        <td className="py-1.5 px-3 text-right text-[#FFB000] tabular">{it.setup?.confidence}%</td>
                        <td className="py-1.5 px-3"><SignalBadge signal={it.trade_status} /></td>
                        <td className="py-1.5 px-3 text-right">
                          <div className="inline-flex gap-1">
                            <Link data-testid={`view-${it.analysis_id}`} to={`/result/${it.analysis_id}`} className="p-1 border border-[#333] hover:border-[#FFB000] text-zinc-400 hover:text-[#FFB000]"><Eye className="w-3 h-3" /></Link>
                            <button data-testid={`del-${it.analysis_id}`} onClick={() => del(it.analysis_id)} className="p-1 border border-[#333] hover:border-[#FF003C] text-zinc-400 hover:text-[#FF003C]"><Trash2 className="w-3 h-3" /></button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </div>
      </div>
    </AppShell>
  );
}

function StatCard({ label, v, color = "#E4E4E7" }) {
  return (
    <div className="border border-[#222] p-2">
      <div className="font-mono text-[10px] text-zinc-500 tracking-widest">{label}</div>
      <div className="font-mono text-xl font-bold mt-0.5 tabular" style={{ color }}>{v}</div>
    </div>
  );
}

function FilterGroup({ label, opts, v, setV, tid }) {
  return (
    <div>
      <div className="font-mono text-[10px] text-zinc-500 tracking-widest mb-1">{label}</div>
      <div className="flex gap-1">
        {opts.map((o) => (
          <button
            key={o}
            data-testid={`filter-${tid}-${o}`}
            onClick={() => setV(o)}
            className={`px-2 py-1 font-mono text-[10px] tracking-widest border ${v === o ? "border-[#FFB000] text-[#FFB000] bg-[#FFB000]/10" : "border-[#333] text-zinc-400"}`}
          >{LABEL[o] || o.toUpperCase()}</button>
        ))}
      </div>
    </div>
  );
}
