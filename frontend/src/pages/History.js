import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Database, ChevronRight, Filter, BarChart3 } from "lucide-react";
import api from "../lib/api";
import { MODES } from "../data/constants";

const RESULT_LABEL = {
  win: { t: "WIN", c: "text-term-buy border-term-buy/50 bg-term-buy/10" },
  loss: { t: "LOSS", c: "text-term-sell border-term-sell/50 bg-term-sell/10" },
  bep: { t: "BEP", c: "text-term-gold border-term-gold/50 bg-term-gold/10" },
  pending: { t: "PENDING", c: "text-[#8b949e] border-term-line" },
};

export default function History() {
  const navigate = useNavigate();
  const [filters, setFilters] = useState({ market: "FUTURES", pair: "", mode: "", result: "", date_from: "", date_to: "" });
  const [data, setData] = useState({ items: [], total: 0 });
  const [stats, setStats] = useState(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    const params = { page, limit: 20 };
    Object.entries(filters).forEach(([k, v]) => {
      if (v) params[k] = v;
    });
    try {
      const [h, s] = await Promise.all([
        api.get("/history", { params }),
        api.get("/history/stats", { params: { market: filters.market || undefined } }),
      ]);
      setData(h.data);
      setStats(s.data);
    } catch {
      /* ignore */
    } finally {
      setLoading(false);
    }
  }, [filters, page]);

  useEffect(() => {
    load();
  }, [load]);

  const set = (k, v) => {
    setPage(1);
    setFilters({ ...filters, [k]: v });
  };

  const totalPages = Math.max(1, Math.ceil(data.total / 20));

  return (
    <div className="max-w-[1400px] mx-auto space-y-5">
      <div>
        <h1 className="font-display font-black text-2xl tracking-tight text-white">ARSIP &amp; EVALUASI</h1>
        <p className="label mt-1">RIWAYAT ANALISIS · STATISTIK PERFORMA · POST-MORTEM AI</p>
      </div>

      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-3" data-testid="stats-panel">
          <div className="panel p-4 border-l-2 border-l-term-amber">
            <div className="label mb-2">WIN RATE</div>
            <div className="font-display font-black text-3xl text-white" data-testid="win-rate">
              {stats.win_rate}<span className="text-term-amber text-lg">%</span>
            </div>
            <div className="label mt-1">{stats.closed} TRADE SELESAI</div>
          </div>
          {[
            ["WIN", stats.counts.win, "text-term-buy"],
            ["LOSS", stats.counts.loss, "text-term-sell"],
            ["BEP", stats.counts.bep, "text-term-gold"],
            ["PENDING", stats.counts.pending, "text-[#8b949e]"],
          ].map(([k, v, c]) => (
            <div key={k} className="panel p-4">
              <div className="label mb-2">{k}</div>
              <div className={`font-display font-black text-3xl ${c}`}>{v}</div>
            </div>
          ))}
        </div>
      )}

      {stats && Object.keys(stats.by_mode || {}).length > 0 && (
        <div className="panel p-5">
          <div className="flex items-center gap-2 mb-3">
            <BarChart3 className="w-3.5 h-3.5 text-term-amber" />
            <span className="label">PERFORMA PER MODE</span>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            {Object.entries(stats.by_mode).map(([m, v]) => {
              const closed = v.win + v.loss + v.bep;
              const wr = closed ? Math.round((v.win / closed) * 100) : 0;
              return (
                <div key={m} className="bg-term-bg border border-term-line p-3">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-white">{m}</span>
                    <span className="label text-term-amber">{wr}% WR</span>
                  </div>
                  <div className="h-1.5 bg-term-panel border border-term-line">
                    <div className="h-full bg-term-buy" style={{ width: `${wr}%` }} />
                  </div>
                  <div className="label mt-2">
                    {v.win}W / {v.loss}L / {v.bep}B / {v.pending}P
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      <div className="panel p-4" data-testid="history-filters">
        <div className="flex items-center gap-2 mb-3">
          <Filter className="w-3.5 h-3.5 text-term-amber" />
          <span className="label">FILTER</span>
        </div>
        <div className="grid sm:grid-cols-3 lg:grid-cols-6 gap-2">
          <select className="term-input text-xs" data-testid="filter-market" value={filters.market} onChange={(e) => set("market", e.target.value)}>
            <option value="">Semua Market</option>
            <option value="FUTURES">Crypto Futures</option>
            <option value="FX">Forex</option>
          </select>
          <input className="term-input text-xs" data-testid="filter-pair" placeholder="PAIR" value={filters.pair} onChange={(e) => set("pair", e.target.value.toUpperCase())} />
          <select className="term-input text-xs" data-testid="filter-mode" value={filters.mode} onChange={(e) => set("mode", e.target.value)}>
            <option value="">Semua Mode</option>
            {MODES.map((m) => <option key={m}>{m}</option>)}
          </select>
          <select className="term-input text-xs" data-testid="filter-result" value={filters.result} onChange={(e) => set("result", e.target.value)}>
            <option value="">Semua Hasil</option>
            <option value="win">Win</option>
            <option value="loss">Loss</option>
            <option value="bep">Break Even</option>
            <option value="pending">Pending</option>
          </select>
          <input className="term-input text-xs" type="date" data-testid="filter-from" value={filters.date_from} onChange={(e) => set("date_from", e.target.value)} />
          <input className="term-input text-xs" type="date" data-testid="filter-to" value={filters.date_to} onChange={(e) => set("date_to", e.target.value)} />
        </div>
      </div>

      {loading ? (
        <div className="label">MEMUAT ARSIP...</div>
      ) : data.items.length === 0 ? (
        <div className="panel p-12 text-center" data-testid="history-empty">
          <Database className="w-10 h-10 text-[#333a44] mx-auto mb-4" />
          <div className="label mb-2">ARSIP KOSONG</div>
          <p className="text-xs text-[#6f7885] max-w-sm mx-auto leading-relaxed">
            Belum ada analisis tersimpan untuk filter ini. Buat setup baru di menu Analisis.
          </p>
        </div>
      ) : (
        <div className="panel overflow-x-auto" data-testid="history-table">
          <table className="term w-full min-w-[820px]">
            <thead>
              <tr>
                <th>Waktu</th>
                <th>Pair</th>
                <th>Market</th>
                <th>Mode</th>
                <th>Bias</th>
                <th>Conf.</th>
                <th>Kondisi</th>
                <th>Hasil</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data.items.map((it) => {
                const r = RESULT_LABEL[it.trade_result] || RESULT_LABEL.pending;
                const bias = (it.setup?.bias || "").toUpperCase();
                return (
                  <tr
                    key={it.analysis_id}
                    data-testid={`history-row-${it.analysis_id}`}
                    onClick={() => navigate(`/history/${it.analysis_id}`)}
                    className="cursor-pointer"
                  >
                    <td className="text-[#8b949e]">{new Date(it.created_at).toLocaleString("id-ID")}</td>
                    <td className="text-white font-bold">{it.pair}</td>
                    <td className="text-[#8b949e]">{it.market}</td>
                    <td className="text-[#8b949e]">{it.mode}</td>
                    <td className={bias === "BUY" ? "text-term-buy font-bold" : bias === "SELL" ? "text-term-sell font-bold" : "text-term-gold font-bold"}>
                      {it.status === "processing" ? (
                        <span className="text-term-amber">PROSES...</span>
                      ) : it.status === "error" ? (
                        <span className="text-term-sell">GAGAL</span>
                      ) : (
                        bias || "-"
                      )}
                    </td>
                    <td className="text-white">{it.setup?.confidence ?? "-"}%</td>
                    <td className="text-[#8b949e]">{it.setup?.market_condition || "-"}</td>
                    <td>
                      <span className={`px-2 py-0.5 text-[9px] font-bold tracking-widest border ${r.c}`}>{r.t}</span>
                    </td>
                    <td><ChevronRight className="w-4 h-4 text-[#4e565f]" /></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="px-3 py-2 border border-term-line label disabled:opacity-30">
            ← SEBELUMNYA
          </button>
          <span className="label">HALAMAN {page} / {totalPages}</span>
          <button disabled={page >= totalPages} onClick={() => setPage(page + 1)} className="px-3 py-2 border border-term-line label disabled:opacity-30">
            BERIKUTNYA →
          </button>
        </div>
      )}
    </div>
  );
}
