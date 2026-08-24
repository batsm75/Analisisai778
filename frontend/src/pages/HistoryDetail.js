import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Loader2, Save, Search, Trash2, Lock } from "lucide-react";
import api from "../lib/api";
import ReportView from "../components/ReportView";

export default function HistoryDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    (async () => {
      const res = await api.get(`/analyses/${id}`);
      setData(res.data);
      setNote(res.data.user_note || "");
    })();
  }, [id]);

  const setResult = async (r) => {
    setBusy("result");
    try {
      const res = await api.patch(`/analyses/${id}/result`, { trade_result: r });
      setData(res.data);
      setMsg(`Status diubah menjadi ${r.toUpperCase()}`);
    } finally {
      setBusy("");
    }
  };

  const saveNote = async () => {
    setBusy("note");
    try {
      const res = await api.put(`/history/${id}/note`, { user_note: note });
      setData(res.data);
      setMsg("Catatan disimpan");
    } finally {
      setBusy("");
    }
  };

  const evaluate = async () => {
    setBusy("eval");
    setMsg("");
    try {
      const res = await api.post(`/history/${id}/evaluate-loss`);
      setData({ ...data, loss_evaluation: res.data.evaluation });
    } catch (e) {
      setMsg(e?.response?.data?.detail || "Evaluasi gagal");
    } finally {
      setBusy("");
    }
  };

  const remove = async () => {
    await api.delete(`/analyses/${id}`);
    navigate("/history");
  };

  if (!data)
    return (
      <div className="flex items-center gap-3 label">
        <Loader2 className="w-4 h-4 animate-spin text-term-amber" /> MEMUAT DETAIL
      </div>
    );

  const ev = data.loss_evaluation;

  return (
    <div className="max-w-[1200px] mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          data-testid="back-history-btn"
          onClick={() => navigate("/history")}
          className="flex items-center gap-2 px-3 py-2 border border-term-line label hover:border-term-amber hover:text-term-amber transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> ARSIP
        </button>
        <div className="flex items-center gap-2">
          {data.trade_result === "loss" && !ev && (
            <button
              data-testid="evaluate-loss-btn"
              onClick={evaluate}
              disabled={busy === "eval"}
              className="flex items-center gap-2 px-3 py-2 border border-term-sell/50 bg-term-sell/10 text-term-sell label hover:bg-term-sell/20 transition-colors"
            >
              {busy === "eval" ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
              EVALUASI LOSS (AI)
            </button>
          )}
          <button
            data-testid="delete-analysis-btn"
            onClick={remove}
            className="p-2 border border-term-line text-[#8b949e] hover:border-term-sell hover:text-term-sell transition-colors"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="panel p-4" data-testid="result-marker">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="label flex items-center gap-2">
            <Lock className="w-3.5 h-3.5 text-term-amber" /> TANDAI HASIL TRADE
          </span>
          <div className="flex gap-1.5">
            {[
              ["win", "WIN", "border-term-buy/60 bg-term-buy/15 text-term-buy"],
              ["loss", "LOSS", "border-term-sell/60 bg-term-sell/15 text-term-sell"],
              ["bep", "BEP", "border-term-gold/60 bg-term-gold/15 text-term-gold"],
              ["pending", "PENDING", "border-term-neutral/60 bg-term-neutral/15 text-term-neutral"],
            ].map(([k, label, active]) => (
              <button
                key={k}
                data-testid={`mark-${k}-btn`}
                disabled={busy === "result"}
                onClick={() => setResult(k)}
                className={`px-3 py-2 text-[10px] font-bold tracking-widest border transition-colors ${
                  data.trade_result === k ? active : "border-term-line text-[#6f7885] hover:text-white"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        {msg && <div className="label text-term-amber mt-3">{msg}</div>}
      </div>

      <div className="panel p-5" data-testid="note-panel">
        <div className="label mb-2">CATATAN MANUAL TRADER</div>
        <textarea
          data-testid="note-input"
          rows={3}
          className="term-input text-xs resize-none"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Catat kondisi psikologis, deviasi eksekusi, atau observasi pasar..."
        />
        <button
          data-testid="save-note-btn"
          onClick={saveNote}
          disabled={busy === "note"}
          className="btn-amber mt-3 px-5 py-2.5 text-[10px] flex items-center gap-2"
        >
          <Save className="w-3.5 h-3.5" /> SIMPAN CATATAN
        </button>
      </div>

      {ev && (
        <div className="panel border-l-2 border-l-term-sell p-5 space-y-3" data-testid="loss-evaluation">
          <div className="label text-term-sell">POST-MORTEM EVALUASI LOSS (AI)</div>
          <div className="font-display font-black text-lg text-white">{ev.verdict}</div>
          {[
            ["AKAR MASALAH", ev.root_cause],
            ["KESALAHAN STRUKTURAL", ev.structural_error],
            ["KESALAHAN EKSEKUSI", ev.execution_error],
            ["KONTEKS PASAR", ev.market_context],
          ].map(([k, v]) =>
            v ? (
              <div key={k}>
                <div className="label mb-1">{k}</div>
                <div className="text-[13px] text-[#c3ccd6] leading-relaxed">{v}</div>
              </div>
            ) : null
          )}
          {Array.isArray(ev.lessons) && (
            <div>
              <div className="label mb-1">PELAJARAN</div>
              <ul className="text-[13px] text-[#c3ccd6] space-y-1 list-disc list-inside">
                {ev.lessons.map((l, i) => <li key={i}>{l}</li>)}
              </ul>
            </div>
          )}
          {Array.isArray(ev.improvement_plan) && (
            <div>
              <div className="label mb-1">RENCANA PERBAIKAN</div>
              <ul className="text-[13px] text-[#c3ccd6] space-y-1 list-disc list-inside">
                {ev.improvement_plan.map((l, i) => <li key={i}>{l}</li>)}
              </ul>
            </div>
          )}
          <div className="label">DAPAT DIHINDARI: {ev.avoidable ? "YA" : "TIDAK"}</div>
        </div>
      )}

      <ReportView analysis={data} />
    </div>
  );
}
