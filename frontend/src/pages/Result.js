import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Loader2, ScanLine, AlertCircle } from "lucide-react";
import api from "../lib/api";
import ReportView from "../components/ReportView";

const STEPS = [
  "Mengambil data provider & menghitung indikator",
  "Membaca chart / konteks persona & metode",
  "Menyusun setup terstruktur",
  "Verifikasi sekunder AI",
];

export default function Result() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    let alive = true;
    let timer = null;
    const load = async () => {
      try {
        const res = await api.get(`/analyses/${id}`);
        if (!alive) return;
        setData(res.data);
        const d = res.data;
        const busy = d?.status === "processing" || d?.verification?.status === "pending";
        if (busy) timer = setTimeout(load, 4000);
      } catch (e) {
        if (alive) setErr(e?.response?.data?.detail || "Gagal memuat hasil analisis");
      }
    };
    load();
    return () => {
      alive = false;
      if (timer) clearTimeout(timer);
    };
  }, [id]);

  useEffect(() => {
    if (data && data.status !== "processing") return;
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(t);
  }, [data]);

  if (err) return <div className="panel p-6 text-term-sell text-sm">{err}</div>;

  if (!data)
    return (
      <div className="flex items-center gap-3 label">
        <Loader2 className="w-4 h-4 animate-spin text-term-amber" /> MEMUAT LAPORAN
      </div>
    );

  if (data.status === "processing") {
    const step = Math.min(STEPS.length - 1, Math.floor(elapsed / 18));
    return (
      <div className="max-w-[720px] mx-auto space-y-4" data-testid="analysis-processing">
        <div className="panel p-6 relative overflow-hidden">
          <div className="absolute left-0 w-full h-[2px] bg-term-amber/70 animate-scan" />
          <div className="flex items-center gap-3 mb-1">
            <Loader2 className="w-5 h-5 animate-spin text-term-amber" />
            <span className="font-display font-black text-xl text-white">
              MENGANALISIS {data.pair}
            </span>
          </div>
          <div className="label mb-6">
            {data.market} · {data.mode} · {(data.timeframes || []).join(" / ")} · {data.source}
          </div>
          <div className="space-y-2">
            {STEPS.map((s, i) => (
              <div key={s} className="flex items-center gap-2 text-[12px]">
                {i < step ? (
                  <ScanLine className="w-3.5 h-3.5 text-term-buy shrink-0" />
                ) : i === step ? (
                  <Loader2 className="w-3.5 h-3.5 text-term-amber animate-spin shrink-0" />
                ) : (
                  <ScanLine className="w-3.5 h-3.5 text-[#333a44] shrink-0" />
                )}
                <span className={i <= step ? "text-white" : "text-[#4e565f]"}>{s}</span>
              </div>
            ))}
          </div>
          <div className="label mt-6 text-[#6f7885]">
            {elapsed}s BERJALAN · PROSES AI BIASANYA 40-90 DETIK. HALAMAN INI AKAN MEMPERBARUI
            SENDIRI, AMAN JIKA DITINGGAL SEBENTAR.
          </div>
        </div>
        <button
          data-testid="back-btn"
          onClick={() => navigate("/terminal")}
          className="flex items-center gap-2 px-3 py-2 border border-term-line label hover:border-term-amber hover:text-term-amber transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> KEMBALI KE ANALISIS
        </button>
      </div>
    );
  }

  if (data.status === "error") {
    return (
      <div className="max-w-[720px] mx-auto space-y-4" data-testid="analysis-error">
        <div className="panel border border-term-sell/40 bg-term-sell/5 p-6">
          <div className="flex items-center gap-2 mb-3">
            <AlertCircle className="w-5 h-5 text-term-sell" />
            <span className="label text-term-sell">ANALISIS GAGAL</span>
          </div>
          <div className="text-[13px] text-[#c3ccd6] leading-relaxed" data-testid="analysis-error-detail">
            {data.error || "Terjadi kesalahan saat memproses analisis."}
          </div>
        </div>
        <button
          data-testid="back-btn"
          onClick={() => navigate("/terminal")}
          className="btn-amber px-6 py-3 text-xs"
        >
          COBA ANALISIS LAGI
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-[1200px] mx-auto space-y-4">
      <div className="flex items-center justify-between">
        <button
          data-testid="back-btn"
          onClick={() => navigate("/terminal")}
          className="flex items-center gap-2 px-3 py-2 border border-term-line text-[10px] font-bold tracking-widest text-[#8b949e] hover:border-term-amber hover:text-term-amber transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> ANALISIS BARU
        </button>
        <button
          data-testid="to-history-btn"
          onClick={() => navigate(`/history/${id}`)}
          className="px-3 py-2 border border-term-line text-[10px] font-bold tracking-widest text-[#8b949e] hover:border-term-amber hover:text-term-amber transition-colors"
        >
          KELOLA DI ARSIP →
        </button>
      </div>
      <ReportView analysis={data} />
    </div>
  );
}
