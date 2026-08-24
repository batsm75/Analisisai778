import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Loader2 } from "lucide-react";
import api from "../lib/api";
import ReportView from "../components/ReportView";

export default function Result() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    let alive = true;
    let timer = null;
    const load = async () => {
      try {
        const res = await api.get(`/analyses/${id}`);
        if (!alive) return;
        setData(res.data);
        if (res.data?.verification?.status === "pending") {
          timer = setTimeout(load, 7000);
        }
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

  if (err) return <div className="panel p-6 text-term-sell text-sm">{err}</div>;
  if (!data)
    return (
      <div className="flex items-center gap-3 label">
        <Loader2 className="w-4 h-4 animate-spin text-term-amber" /> MEMUAT LAPORAN
      </div>
    );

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
