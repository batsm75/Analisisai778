import React, { useMemo, useState } from "react";
import { BookOpen, Search, ShieldAlert, ListOrdered } from "lucide-react";
import { GLOSSARY, HOW_TO_READ } from "../data/constants";

export default function Guide() {
  const [q, setQ] = useState("");
  const list = useMemo(
    () =>
      GLOSSARY.filter(
        (g) =>
          g.term.toLowerCase().includes(q.toLowerCase()) ||
          g.desc.toLowerCase().includes(q.toLowerCase())
      ),
    [q]
  );

  return (
    <div className="max-w-[1200px] mx-auto space-y-5">
      <div>
        <h1 className="font-display font-black text-2xl tracking-tight text-white">PANDUAN TRADER</h1>
        <p className="label mt-1">GLOSSARY · CARA BACA HASIL AI · DISCLAIMER RISIKO</p>
      </div>

      <div className="panel p-5" data-testid="how-to-read">
        <div className="flex items-center gap-2 mb-4">
          <ListOrdered className="w-3.5 h-3.5 text-term-amber" />
          <span className="label text-term-amber">CARA BACA HASIL ANALISIS AI</span>
        </div>
        <div className="grid md:grid-cols-2 gap-2">
          {HOW_TO_READ.map((h, i) => (
            <div
              key={h.title}
              className="border-l-2 border-l-term-amber/50 bg-term-bg px-4 py-3 animate-rise"
              style={{ animationDelay: `${i * 50}ms` }}
            >
              <div className="text-xs font-bold text-white mb-1">{h.title}</div>
              <div className="text-[12px] text-[#a8b2bd] leading-relaxed">{h.body}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="panel p-5" data-testid="glossary">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <BookOpen className="w-3.5 h-3.5 text-term-amber" />
            <span className="label text-term-amber">DAFTAR ISTILAH (GLOSSARY)</span>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="w-3.5 h-3.5 text-[#4e565f] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              data-testid="glossary-search"
              className="term-input text-xs pl-9"
              placeholder="Cari istilah: pips, liquidity, OTE..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
        </div>
        <div className="grid md:grid-cols-2 gap-2">
          {list.map((g) => (
            <div key={g.term} className="bg-term-bg border border-term-line px-4 py-3">
              <div className="text-xs font-bold text-term-amber mb-1">{g.term}</div>
              <div className="text-[12px] text-[#a8b2bd] leading-relaxed">{g.desc}</div>
            </div>
          ))}
          {list.length === 0 && <div className="label">TIDAK ADA HASIL</div>}
        </div>
      </div>

      <div className="panel border border-term-sell/40 bg-term-sell/5 p-6" data-testid="risk-disclaimer">
        <div className="flex items-center gap-2 mb-3">
          <ShieldAlert className="w-4 h-4 text-term-sell" />
          <span className="label text-term-sell">DISCLAIMER RISIKO TRADING</span>
        </div>
        <ul className="text-[13px] text-[#c3ccd6] space-y-2 leading-relaxed list-disc list-inside">
          <li>Seluruh output terminal ini adalah informasi dan analisis, <b>bukan nasihat keuangan</b>.</li>
          <li>Trading margin/futures dan forex memiliki risiko kehilangan seluruh modal Anda.</li>
          <li>Confidence score AI adalah estimasi probabilistik, bukan jaminan hasil.</li>
          <li>Terminal ini tidak membuka, mengubah, atau mengeksekusi order di exchange manapun.</li>
          <li>Gunakan risiko per transaksi yang wajar dan jangan pernah memindahkan stop loss demi menghindari loss.</li>
          <li>Data provider eksternal dapat mengalami delay, rate limit, atau perbedaan harga antar bursa.</li>
          <li>Keputusan akhir dan seluruh konsekuensinya sepenuhnya menjadi tanggung jawab Anda.</li>
        </ul>
      </div>
    </div>
  );
}
