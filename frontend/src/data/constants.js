export const MODES = ["Scalping", "Intraday", "Swing"];

export const MODE_TFS = {
  Scalping: ["M5", "M15", "M30"],
  Intraday: ["M15", "H1", "H4"],
  Swing: ["H1", "H4", "D1"],
};

export const PIPS_TARGET = {
  Scalping: "40 - 100 pips",
  Intraday: "100 - 400 pips",
  Swing: "400 - 1000 pips",
};

export const ANALYSIS_STYLES = ["Agresif", "Balance", "Standar"];
export const RR_RATIOS = ["1:1.2", "1:1.5", "1:2", "1:2.5", "1:3", "1:4", "1:5"];
export const TP_LEVELS = ["TP1", "TP2", "TP3"];
export const RISK_OPTIONS = ["0.5%", "1%", "1.5%", "2%", "3%", "5%"];
export const LOT_SIZES = ["0.01", "0.05", "0.10", "0.50", "1.00"];

export const AI_PERSONAS = [
  { name: "Standar (Elite Quant AI)", desc: "Mesin kuantitatif murni tanpa bias persona." },
  { name: "Sulianto Indria Putra", desc: "Disiplin, manajemen risiko ketat, belajar dari kegagalan." },
  { name: "Timothy Ronald", desc: "Sentimen kripto, agresif, psikologi market, narasi makro." },
  { name: "Kalimasada", desc: "Teknikal mendalam, rotasi likuiditas, on-chain, price action." },
  { name: "Rizky Aditama", desc: "Momentum candle forex, price action win-rate tinggi." },
  { name: "Goldwin", desc: "Spesialis XAU/Gold, level psikologis, reaksi news emas." },
  { name: "Andy Senjaya", desc: "Struktur pasar sistematis, konfirmasi bertingkat, sabar." },
  { name: "Andre Rizky", desc: "Scalper presisi, killzone sesi, eksekusi cepat." },
  { name: "Gabriel Rey", desc: "Siklus market jangka panjang, on-chain, makro." },
  { name: "Andry Hakim", desc: "Teknikal murni, probabilitas statistik, risiko ketat." },
  { name: "Yayin", desc: "Agresif, peka sentimen instan, momentum altcoin, whale." },
  { name: "Felicia Putri Tjiasaka", desc: "Edukatif, fundamental, penjelasan sederhana & risiko." },
  { name: "Gema Goeyardi", desc: "Chart pattern klasik, disiplin teknikal, psikologi trading." },
  { name: "Sigit Purnomo", desc: "Sistematis, backtest-driven, filter sinyal ketat." },
];

export const ANALYSIS_METHODS = [
  "Price Action",
  "Smart Money Concept (SMC)",
  "ICT Concept",
  "Wyckoff Method",
  "Supply & Demand",
  "Order Block",
  "Fair Value Gap (FVG)",
  "Liquidity Sweep",
  "Liquidity Grab",
  "Stop Hunt",
  "Breakout Retest",
  "Fibonacci Retracement",
  "Fibonacci OTE",
  "EMA Trend System",
  "Bollinger Bands",
  "VWAP",
  "Volume Profile",
  "Premium Discount Zone",
  "Session Killzone",
  "London Breakout",
  "New York Reversal",
  "Asian Range Setup",
  "Delta Volume",
  "Order Flow Analysis",
  "Footprint Logic",
  "Bid Ask Imbalance",
  "Sniper Entry Confirmation",
  "Volatility Compression",
  "Expansion Range Theory",
  "Trendline Liquidity",
  "Market Structure Shift (MSS)",
  "Break of Structure (BOS)",
  "Change of Character (CHoCH)",
  "RSI Divergence",
  "MACD Momentum",
  "ATR Volatility",
  "Multi Time Frame Analysis (MTF)",
  "Funding Rate Analysis",
  "Open Interest Analysis",
  "Liquidation Cluster Mapping",
  "Whale Activity Tracking",
  "Macroeconomic Flow Analysis",
  "Central Bank Policy Divergence",
  "Real-time ETF Flow Tracking",
  "Yield Curve Analysis",
  "Geopolitical Risk Scoring",
  "Retail Sentiment Contrarian",
  "Elliott Wave",
  "Ichimoku Cloud",
  "Harmonic Patterns",
];

export const PREDICT_CATEGORIES = [
  "Makroekonomi",
  "Geopolitik",
  "Keuangan / Finance",
  "Sentimen Pasar",
];

export const GLOSSARY = [
  { term: "SMC / Smart Money Concept", desc: "Pendekatan membaca jejak order institusi (order block, FVG, liquidity) alih-alih indikator klasik." },
  { term: "ICT Concept", desc: "Kerangka Inner Circle Trader: killzone, liquidity, dan pemetaan eksekusi algoritma." },
  { term: "Pips", desc: "Satuan pergerakan harga terkecil. Di EURUSD 1 pip = 0.0001; di XAUUSD 1 pip biasanya = 0.1 poin." },
  { term: "Entry Zone", desc: "Rentang harga yang dianggap ideal untuk membuka posisi, bukan satu angka mati." },
  { term: "Stop Loss (SL)", desc: "Batas kerugian otomatis. Jika harga menyentuh SL, ide setup dianggap gagal." },
  { term: "Take Profit (TP)", desc: "Target keuntungan bertingkat. TP1 paling dekat, TP3 paling jauh." },
  { term: "R:R (Risk/Reward)", desc: "Perbandingan risiko dan potensi profit. 1:2 berarti risiko 1 untuk potensi 2." },
  { term: "Liquidity", desc: "Kumpulan order di pasar. Harga sering bergerak untuk 'mengambil' likuiditas ini." },
  { term: "Liquidity Sweep", desc: "Harga menembus high/low untuk memicu stop order, lalu berbalik arah." },
  { term: "OTE (Optimal Trade Entry)", desc: "Area entry Fibonacci 0.62–0.79 pada retracement tren." },
  { term: "Order Block", desc: "Area candle terakhir sebelum pergerakan besar; jejak order institusi." },
  { term: "FVG (Fair Value Gap)", desc: "Celah harga akibat pergerakan cepat; sering diisi kembali." },
  { term: "Area Buyer", desc: "Zona harga di mana tekanan beli historis dominan (demand)." },
  { term: "Area Seller", desc: "Zona harga di mana tekanan jual historis dominan (supply)." },
  { term: "Market Structure", desc: "Pola higher high/higher low (naik) atau lower high/lower low (turun)." },
  { term: "BOS / CHoCH", desc: "BOS = struktur lanjut searah tren. CHoCH = tanda awal pembalikan arah." },
  { term: "Spike Detection", desc: "Lonjakan harga tajam. Bisa karena rilis berita (News Spike) atau hanya penyapuan likuiditas (Liquidity Sweep)." },
  { term: "Killzone", desc: "Jam volatilitas tinggi, umumnya open London dan open New York." },
  { term: "Leverage", desc: "Pengali modal di futures. Semakin tinggi, semakin cepat likuidasi terjadi." },
  { term: "Lot Size", desc: "Ukuran posisi di forex. 0.01 lot = 1 microlot ≈ $0.1 per pip di pair USD." },
  { term: "Confidence", desc: "Estimasi keyakinan model AI, bukan jaminan hasil." },
  { term: "Invalidasi Setup", desc: "Kondisi yang membuat ide trading tidak berlaku lagi walau SL belum kena." },
  { term: "Funding Rate", desc: "Biaya berkala di perpetual futures; indikator sentimen long vs short." },
  { term: "Open Interest", desc: "Jumlah kontrak terbuka; kenaikan berarti uang baru masuk pasar." },
];

export const HOW_TO_READ = [
  { title: "1. Lihat Bias dulu", body: "BUY (hijau), SELL (merah), atau NEUTRAL (kuning). Kalau NEUTRAL, sebaiknya tidak masuk pasar." },
  { title: "2. Cek Market Condition", body: "Uptrend/Downtrend cocok untuk trend following. Sideways rawan fake signal — perkecil target." },
  { title: "3. Bandingkan Area Buyer & Area Seller", body: "Entry BUY paling sehat dekat Area Buyer, bukan di tengah-tengah range." },
  { title: "4. Tentukan ukuran posisi dari SL", body: "Jarak SL menentukan lot/leverage. Jangan pernah menyesuaikan SL supaya lot besar terasa aman." },
  { title: "5. Baca Spike Detection", body: "Jika News Spike, hindari entry sebelum harga stabil. Jika Liquidity Sweep, justru sering jadi peluang reversal." },
  { title: "6. Cek Invalidasi Setup", body: "Kalau kondisi invalidasi terjadi, keluar walau SL belum tersentuh." },
  { title: "7. Confidence bukan kepastian", body: "Confidence 80% tetap bisa loss. Yang menjaga akun adalah manajemen risiko, bukan skor AI." },
];
