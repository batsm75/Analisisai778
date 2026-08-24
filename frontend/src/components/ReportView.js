import React from "react";
import {
  ShieldAlert,
  Copy,
  Target,
  TrendingUp,
  TrendingDown,
  Minus,
  Zap,
  CheckCircle,
  AlertTriangle,
  Layers,
} from "lucide-react";

const biasStyle = (bias) => {
  const b = (bias || "").toUpperCase();
  if (b === "BUY") return { text: "text-term-buy", bg: "bg-term-buy/10", border: "border-term-buy/50", Icon: TrendingUp };
  if (b === "SELL") return { text: "text-term-sell", bg: "bg-term-sell/10", border: "border-term-sell/50", Icon: TrendingDown };
  return { text: "text-term-gold", bg: "bg-term-gold/10", border: "border-term-gold/50", Icon: Minus };
};

const copy = (v) => navigator.clipboard?.writeText(String(v ?? ""));

function Stat({ label, value, tone = "text-white", pips, testid }) {
  return (
    <div className="panel p-4 flex flex-col justify-between group" data-testid={testid}>
      <div className="flex items-start justify-between gap-2">
        <span className="label">{label}</span>
        <button
          onClick={() => copy(value)}
          className="text-[#4e565f] hover:text-term-amber transition-colors"
          aria-label={`copy ${label}`}
        >
          <Copy className="w-3.5 h-3.5" />
        </button>
      </div>
      <div className={`mt-4 font-display font-black text-2xl tracking-tight ${tone}`}>{value || "-"}</div>
      {pips ? <div className={`text-[10px] font-bold mt-1 ${tone}`}>{pips}</div> : null}
    </div>
  );
}

function Block({ title, children, icon: Icon, accent = "border-l-term-amber", testid }) {
  if (!children) return null;
  return (
    <div className={`panel border-l-2 ${accent} p-5`} data-testid={testid}>
      <div className="flex items-center gap-2 mb-3">
        {Icon && <Icon className="w-3.5 h-3.5 text-term-amber" />}
        <span className="label">{title}</span>
      </div>
      <div className="text-[13px] leading-relaxed text-[#c3ccd6] whitespace-pre-line">{children}</div>
    </div>
  );
}

export default function ReportView({ analysis }) {
  if (!analysis?.setup) return null;
  const s = analysis.setup;
  const bs = biasStyle(s.bias);
  const confidence = Number(s.confidence || 0);
  const tps = Array.isArray(s.take_profits) ? s.take_profits : [];
  const spike = s.spike_detection || {};
  const ver = analysis.verification;

  return (
    <div className="space-y-4" data-testid="report-view">
      <div className={`panel border ${bs.border} ${bs.bg} p-5 sm:p-6`}>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <bs.Icon className={`w-9 h-9 ${bs.text}`} />
            <div>
              <div className="font-display font-black text-3xl sm:text-4xl tracking-tight text-white leading-none">
                {analysis.pair}
              </div>
              <div className="label mt-1.5">
                {analysis.market} · {analysis.mode} · {(analysis.timeframes || []).join(" / ")} · {analysis.source}
              </div>
            </div>
          </div>
          <div className="text-right">
            <div className={`font-display font-black text-3xl ${bs.text}`} data-testid="bias-value">
              {(s.bias || "NEUTRAL").toUpperCase()}
            </div>
            <div className="label mt-1">TARGET {s.target_pips || "-"}</div>
          </div>
        </div>

        <div className="mt-6">
          <div className="flex items-center justify-between mb-2">
            <span className="label">CONFIDENCE / PROBABILITAS</span>
            <span className={`text-xs font-bold ${bs.text}`} data-testid="confidence-value">{confidence}%</span>
          </div>
          <div className="h-2 bg-term-bg border border-term-line">
            <div
              className={`h-full transition-all duration-700 ${
                confidence >= 70 ? "bg-term-buy" : confidence >= 50 ? "bg-term-gold" : "bg-term-sell"
              }`}
              style={{ width: `${Math.min(100, confidence)}%` }}
            />
          </div>
          <div className="flex flex-wrap gap-4 mt-4 label">
            <span>R:R {s.rr || "-"}</span>
            <span>
              MARKET CONDITION:{" "}
              <span
                className={
                  s.market_condition === "Uptrend"
                    ? "text-term-buy"
                    : s.market_condition === "Downtrend"
                    ? "text-term-sell"
                    : "text-term-gold"
                }
                data-testid="market-condition"
              >
                {s.market_condition || "-"}
              </span>
            </span>
            {s.entry_zone && (
              <span>
                ENTRY ZONE: <span className="text-white">{s.entry_zone.low} – {s.entry_zone.high}</span>
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <Stat label="ENTRY" value={s.entry} testid="stat-entry" />
        <Stat label="STOP LOSS" value={s.stop_loss} tone="text-term-sell" pips={s.sl_pips ? `-${s.sl_pips} pips` : null} testid="stat-sl" />
        {tps.slice(0, 2).map((tp, i) => (
          <Stat
            key={i}
            label={tp.label || `TP${i + 1}`}
            value={tp.price}
            tone="text-term-buy"
            pips={tp.pips ? `+${tp.pips} pips` : null}
            testid={`stat-tp${i + 1}`}
          />
        ))}
      </div>
      {tps.length > 2 && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {tps.slice(2).map((tp, i) => (
            <Stat
              key={i}
              label={tp.label || `TP${i + 3}`}
              value={tp.price}
              tone="text-term-buy"
              pips={tp.pips ? `+${tp.pips} pips` : null}
              testid={`stat-tp${i + 3}`}
            />
          ))}
        </div>
      )}

      <div className="grid md:grid-cols-2 gap-3">
        <div className="panel border-l-2 border-l-term-buy p-5" data-testid="area-buyer">
          <div className="label mb-2 text-term-buy">AREA BUYER (DEMAND)</div>
          <div className="text-sm text-white">{s.area_buyer || "-"}</div>
        </div>
        <div className="panel border-l-2 border-l-term-sell p-5" data-testid="area-seller">
          <div className="label mb-2 text-term-sell">AREA SELLER (SUPPLY)</div>
          <div className="text-sm text-white">{s.area_seller || "-"}</div>
        </div>
      </div>

      <div className="panel border-l-2 border-l-term-cyan p-5" data-testid="spike-detection">
        <div className="flex items-center gap-2 mb-2">
          <Zap className="w-3.5 h-3.5 text-term-cyan" />
          <span className="label">SPIKE DETECTION</span>
          <span
            className={`px-2 py-0.5 text-[9px] font-bold tracking-widest border ${
              spike.type === "News Spike"
                ? "border-term-sell/50 text-term-sell bg-term-sell/10"
                : spike.type === "Liquidity Sweep"
                ? "border-term-gold/50 text-term-gold bg-term-gold/10"
                : "border-term-line text-[#8b949e]"
            }`}
          >
            {spike.type || "NONE"}
          </span>
        </div>
        <div className="text-[13px] text-[#c3ccd6] leading-relaxed">{spike.detail || "Tidak ada lonjakan signifikan terdeteksi."}</div>
      </div>

      {ver && ver.status === "pending" && (
        <div className="panel border border-term-amber/40 bg-term-amber/5 p-4 flex items-center gap-3" data-testid="verification-pending">
          <span className="w-3 h-3 border-2 border-term-amber border-t-transparent rounded-full animate-spin" />
          <div className="label text-term-amber">VERIFIKASI SEKUNDER AI SEDANG BERJALAN...</div>
        </div>
      )}

      {ver && ver.status !== "pending" && (
        <div
          className={`panel border p-4 flex items-start gap-3 ${
            ver.verified ? "border-term-buy/40 bg-term-buy/5" : "border-term-gold/40 bg-term-gold/5"
          }`}
          data-testid="verification-panel"
        >
          {ver.verified ? (
            <CheckCircle className="w-4 h-4 text-term-buy mt-0.5 shrink-0" />
          ) : (
            <AlertTriangle className="w-4 h-4 text-term-gold mt-0.5 shrink-0" />
          )}
          <div>
            <div className="label mb-1">
              VERIFIKASI SEKUNDER {ver.score != null ? `· SKOR ${ver.score}` : ""} · {ver.verifier}
            </div>
            <div className="text-[13px] text-[#c3ccd6]">{ver.reason}</div>
          </div>
        </div>
      )}

      <Block title="STRUKTUR PASAR" icon={Layers} testid="block-structure">{s.market_structure}</Block>
      <Block title="ALASAN TEKNIKAL" icon={Target} testid="block-technical">{s.technical_reasoning}</Block>
      <Block title="KONTEKS FUNDAMENTAL & NEWS" accent="border-l-term-cyan" testid="block-fundamental">
        {s.fundamental_context}
      </Block>
      <div className="grid md:grid-cols-2 gap-3">
        <Block title="DAMPAK SESI" accent="border-l-term-gold" testid="block-session">{s.session_impact}</Block>
        <Block title="KORELASI INTERMARKET" accent="border-l-term-gold" testid="block-intermarket">{s.intermarket}</Block>
      </div>
      <Block title="INVALIDASI SETUP" accent="border-l-term-sell" testid="block-invalidation">{s.invalidation}</Block>
      <Block title="CATATAN EKSEKUSI" testid="block-execution">{s.execution_note}</Block>

      {analysis.indicators && (
        <div className="panel p-5" data-testid="indicator-panel">
          <div className="label mb-3">INDIKATOR MATEMATIS ({(analysis.timeframes || [])[0]})</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-[11px]">
            {[
              ["RSI 14", analysis.indicators.rsi],
              ["EMA 20", analysis.indicators.ema20],
              ["EMA 50", analysis.indicators.ema50],
              ["ATR 14", analysis.indicators.atr],
              ["MACD", analysis.indicators.macd?.macd],
              ["SIGNAL", analysis.indicators.macd?.signal],
              ["SWING HIGH", analysis.indicators.swing_high],
              ["SWING LOW", analysis.indicators.swing_low],
            ].map(([k, v]) => (
              <div key={k} className="bg-term-bg border border-term-line px-3 py-2">
                <div className="label mb-1">{k}</div>
                <div className="text-white font-semibold">{v ?? "-"}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="panel border border-term-sell/40 bg-term-sell/5 p-5 flex items-start gap-3" data-testid="risk-panel">
        <ShieldAlert className="w-5 h-5 text-term-sell shrink-0 mt-0.5" />
        <div>
          <div className="label text-term-sell mb-1.5">PERINGATAN RISIKO</div>
          <div className="text-[13px] text-[#c3ccd6] leading-relaxed">
            {s.risk_warning ||
              "Setup ini adalah estimasi probabilistik model AI, bukan jaminan hasil."}
          </div>
          <div className="label mt-3 leading-relaxed text-[#6f7885]">
            DISCLAIMER: OUTPUT INI BERSIFAT INFORMASI &amp; ANALISIS, BUKAN NASIHAT KEUANGAN.
            TERMINAL TIDAK MENGEKSEKUSI ORDER APAPUN. KEPUTUSAN AKHIR SEPENUHNYA MILIK ANDA.
          </div>
        </div>
      </div>
    </div>
  );
}
