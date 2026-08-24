import React, { useEffect, useState } from "react";
import { Activity, ShieldCheck, Lock } from "lucide-react";
import { useAuth } from "../App";
import { Navigate } from "react-router-dom";

export default function Login() {
  const { user, loading } = useAuth();
  const [clock, setClock] = useState(new Date());

  useEffect(() => {
    const t = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  if (loading) return null;
  if (user) return <Navigate to="/terminal" replace />;

  const handleLogin = () => {
    // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    const redirectUrl = window.location.origin + "/terminal";
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <div className="min-h-screen relative z-10 flex flex-col">
      <div className="border-b border-term-line bg-term-rail px-4 py-2 flex items-center justify-between">
        <div className="label text-term-amber">APEXQUANT ELITE // SECURE ACCESS</div>
        <div className="label">{clock.toLocaleTimeString("id-ID")} WIB</div>
      </div>

      <div className="flex-1 grid lg:grid-cols-[1.15fr_1fr]">
        <div className="p-8 sm:p-16 flex flex-col justify-center border-r border-term-line">
          <div className="flex items-center gap-3 mb-10 animate-rise">
            <div className="w-10 h-10 bg-term-amber flex items-center justify-center">
              <Activity className="w-6 h-6 text-term-bg" strokeWidth={2.6} />
            </div>
            <div>
              <div className="font-display font-black text-2xl tracking-tight text-white leading-none">
                APEX<span className="text-term-amber">QUANT</span>
              </div>
              <div className="label mt-1">ELITE FX &amp; FUTURES TERMINAL</div>
            </div>
          </div>

          <h1
            className="font-display font-black text-4xl sm:text-6xl leading-[0.95] tracking-tight text-white mb-8 animate-rise"
            style={{ animationDelay: "80ms" }}
          >
            INTELIJEN
            <br />
            PASAR UNTUK
            <br />
            <span className="text-term-amber">EKSEKUTOR</span>
            <br />
            DISIPLIN.
          </h1>

          <p
            className="text-sm text-[#8b949e] max-w-lg leading-relaxed mb-12 animate-rise"
            style={{ animationDelay: "160ms" }}
          >
            Terminal analisis AI untuk crypto futures &amp; forex. Setup terstruktur,
            deteksi likuiditas, konteks makro, dan evaluasi historis. Tanpa eksekusi order
            otomatis — keputusan tetap milik Anda.
          </p>

          <button
            data-testid="google-login-btn"
            onClick={handleLogin}
            className="btn-amber px-8 py-4 text-xs w-fit flex items-center gap-3 animate-rise"
            style={{ animationDelay: "240ms" }}
          >
            <Lock className="w-4 h-4" />
            MASUK DENGAN GOOGLE
          </button>

          <div className="flex items-center gap-2 mt-6 label">
            <ShieldCheck className="w-3.5 h-3.5 text-term-buy" />
            SESI TERSIMPAN PERMANEN VIA AKUN GOOGLE
          </div>
        </div>

        <div className="hidden lg:flex flex-col justify-between p-10 bg-term-panel">
          <div className="space-y-px">
            {[
              ["ANALISIS", "Upload Chart 3TF + Live Data Multi-Provider"],
              ["PROVIDER", "Binance · Bitget · TwelveData · Sosovalue"],
              ["MESIN AI", "Gemini + Verifikasi Sekunder"],
              ["STRUKTUR", "Area Buyer/Seller · Spike Detection"],
              ["PREDIKSI", "Makro · Geopolitik · Sentimen · Arah"],
              ["ARSIP", "Win / Loss / BEP + Post-Mortem AI"],
            ].map(([k, v], i) => (
              <div
                key={k}
                className="border-l-2 border-term-amber/40 hover:border-term-amber bg-term-bg/60 px-5 py-4 transition-colors animate-rise"
                style={{ animationDelay: `${i * 70}ms` }}
              >
                <div className="label text-term-amber mb-1">{k}</div>
                <div className="text-xs text-[#c3ccd6]">{v}</div>
              </div>
            ))}
          </div>
          <div className="label leading-relaxed text-[#5b636e]">
            DISCLAIMER: SELURUH OUTPUT ADALAH INFORMASI DAN ANALISIS, BUKAN NASIHAT KEUANGAN.
            TRADING MENGANDUNG RISIKO KEHILANGAN MODAL.
          </div>
        </div>
      </div>
    </div>
  );
}
