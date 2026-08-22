import React, { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { Terminal, TrendingUp, Bot, ShieldCheck } from "lucide-react";

export default function Login() {
  const navigate = useNavigate();
  const { user, loading } = useAuth();

  useEffect(() => {
    if (!loading && user) navigate("/analyze", { replace: true });
  }, [user, loading, navigate]);

  const handleGoogle = () => {
    // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    const redirectUrl = window.location.origin + "/analyze";
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <div className="min-h-screen bg-[#050505] relative overflow-hidden">
      <div className="absolute inset-0 grid-bg opacity-40" />
      <div className="absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-black/60" />

      <div className="relative z-10 border-b border-[#222] bg-[#0A0A0A]/60 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <Terminal className="w-6 h-6 text-[#FFB000]" strokeWidth={1.5} />
            <div>
              <div className="font-mono text-xs tracking-[0.25em] text-[#FFB000]">APEXQUANT</div>
              <div className="font-mono text-[10px] tracking-[0.25em] text-zinc-500">ELITE TERMINAL v1.0</div>
            </div>
          </div>
          <div className="hidden md:flex items-center gap-6 font-mono text-[10px] tracking-widest text-zinc-500 uppercase">
            <span><span className="text-[#00FF41]">●</span> Sistem Online</span>
            <span>UTC {new Date().toISOString().slice(11, 19)}</span>
          </div>
        </div>
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 pt-16 pb-24 grid md:grid-cols-2 gap-12 items-center">
        <div>
          <div className="font-mono text-[10px] tracking-[0.3em] text-[#FFB000] mb-4 flex items-center gap-2">
            <span className="w-6 h-px bg-[#FFB000]" /> FOREX + CRYPTO FUTURES INSTITUSIONAL
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-black tracking-tight leading-[1.05] text-zinc-100">
            Setup Trading
            <br />
            <span className="text-[#FFB000]">Hasil Analisis AI.</span>
            <br />
            Tanpa Eksekusi Order.
          </h1>
          <p className="mt-6 text-zinc-400 text-sm sm:text-base max-w-xl leading-relaxed">
            Analisis chart multi-timeframe otomatis (M5/M15/M30 untuk scalping hingga H1/H4/D1 untuk swing) bertenaga
            Gemini 2.5 Pro. Lengkap dengan setup entry/SL/TP, prediksi berita, dan jurnal trading beserta evaluasi
            post-mortem saat loss.
          </p>

          <div className="mt-8 grid grid-cols-1 sm:grid-cols-3 gap-3 max-w-2xl">
            {[
              { icon: TrendingUp, k: "ANALISIS AI", v: "Multi-timeframe sesuai mode" },
              { icon: Bot, k: "PREDIKSI BERITA", v: "Dampak makro & skenario pasar" },
              { icon: ShieldCheck, k: "RIWAYAT & EVALUASI", v: "Post-mortem saat loss" },
            ].map((f, i) => (
              <div key={i} className="panel p-3 flex items-start gap-2">
                <f.icon className="w-4 h-4 text-[#FFB000] mt-0.5" strokeWidth={1.5} />
                <div>
                  <div className="font-mono text-[10px] text-[#FFB000] tracking-widest">{f.k}</div>
                  <div className="text-[11px] text-zinc-400 leading-snug mt-0.5">{f.v}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="panel glow-amber p-6 sm:p-8">
          <div className="font-mono text-[10px] tracking-[0.3em] text-zinc-500 mb-2">// PROTOKOL.AKSES</div>
          <h2 className="text-xl font-bold tracking-tight text-zinc-100">Masuk Terminal</h2>
          <p className="mt-2 text-xs text-zinc-500 font-mono">
            Autentikasi dengan akun Google Anda untuk mengakses analisis dan riwayat.
          </p>

          <button
            data-testid="btn-google-login"
            onClick={handleGoogle}
            className="mt-6 w-full flex items-center justify-center gap-3 bg-[#FFB000] text-black font-semibold rounded-none py-3 hover:bg-[#D4AF37] transition-colors"
          >
            <svg viewBox="0 0 48 48" width="18" height="18">
              <path fill="#000" d="M43.6 20.5H42V20H24v8h11.3c-1.6 4.6-6 8-11.3 8-6.6 0-12-5.4-12-12s5.4-12 12-12c3 0 5.8 1.1 7.9 3l5.7-5.7C34 6.3 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z" />
            </svg>
            <span className="font-mono tracking-widest text-sm">MASUK DENGAN GOOGLE</span>
          </button>

          <div className="hz-line my-6" />
          <div className="grid grid-cols-2 gap-3 font-mono text-[10px] text-zinc-500 tracking-wider">
            <div className="flex items-center justify-between border border-[#222] px-2 py-1.5"><span>SESI</span><span className="text-[#00FF41]">AMAN</span></div>
            <div className="flex items-center justify-between border border-[#222] px-2 py-1.5"><span>AUTH</span><span className="text-[#FFB000]">GOOGLE</span></div>
            <div className="flex items-center justify-between border border-[#222] px-2 py-1.5"><span>EKSEKUSI</span><span className="text-[#FF003C]">NONAKTIF</span></div>
            <div className="flex items-center justify-between border border-[#222] px-2 py-1.5"><span>MODE</span><span className="text-zinc-200">ANALISIS</span></div>
          </div>

          <p className="mt-6 text-[10px] text-zinc-600 leading-relaxed">
            ApexQuant hanya memberikan output analitis. Tidak ada order yang dieksekusi atas nama Anda. Bukan saran keuangan.
          </p>
        </div>
      </div>
    </div>
  );
}
