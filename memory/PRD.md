# ApexQuant Elite — FX & Futures Terminal (PRD)

## Problem Statement (original)
Web app analisis trading berbasis AI untuk trader crypto futures dan forex: menghasilkan setup,
sinyal, insight pasar, dan evaluasi historis TANPA eksekusi order otomatis.
Referensi kode React v3 dari user, dengan instruksi khusus:
- HAPUS menu Dashboard / Market Insider
- Tampilan seperti Bloomberg Terminal
- Login Google OAuth, sesi & histori tersimpan permanen per akun Google

## Stack
- Frontend: React 18 (CRA, JS) + Tailwind + react-router-dom + lucide-react + TradingView widgets
- Backend: FastAPI (server.py, ai.py, providers.py, indicators.py)
- DB: MongoDB (apexquant_db)
- AI: Gemini `gemini-3.1-pro-preview` via emergentintegrations + EMERGENT_LLM_KEY
- Auth: Emergent-managed Google OAuth, httpOnly cookie `session_token` (7 hari)

## Design language
Bloomberg terminal: bg #08090b, panel #0e1013, accent amber #ffb000, IBM Plex Mono + Archivo,
sidebar tetap 5 menu, ticker berjalan, tabel data padat, grain overlay.

## Implemented (2026-06)
- Auth Google (Emergent) → redirect ke /terminal, /api/auth/me, logout
- Settings per user: mode, analysis style, R:R, TP level, risk %, leverage, lot size,
  showPips, verifikasi sekunder, **Dashboard Persona AI (14 tokoh)**, **50+ metode analisis**.
  Kolom "pair favorit" DIHAPUS sesuai permintaan.
- AI Trading Setup:
  - Live Data: fetch 3 timeframe paralel (Binance → fallback Bitget; TwelveData untuk FX),
    indikator EMA/RSI/ATR/MACD + swing + deteksi volatility spike, Sosovalue (crypto & FX)
  - Upload Chart: 3 screenshot (PNG/JPEG/WEBP, maks 6MB) → Gemini vision
  - Output: bias, entry zone, SL, TP bertingkat + pips, R:R, confidence, market structure,
    **Area Buyer**, **Area Seller**, **Market Condition**, **Spike Detection (News Spike / Liquidity Sweep)**,
    technical reasoning, fundamental/news, session impact, intermarket, invalidasi, risk warning
  - Target pips per mode: Scalping 40-100 / Intraday 100-400 / Swing 400-1000
  - Verifikasi sekunder Gemini dijalankan background (poll di halaman Result)
- Prediksi/News: kategori makro/geopolitik/finance/sentimen; output Ringkasan, Dampak Pasar,
  Aset Terkait, Skenario, **Prediksi Arah Pergerakan** (direction, horizon, narasi, level kunci, warning)
- Arsip: filter market/pair/mode/hasil/tanggal + pagination, statistik win/loss/BEP + per mode,
  tandai Win/Loss/BEP/Pending, catatan manual, post-mortem AI untuk loss
- Panduan: glossary (24 istilah, searchable), 7 langkah cara baca hasil AI, disclaimer risiko
- TradingView advanced chart + kalender ekonomi
- Rate limiting per user, provider_logs audit, retry+backoff, cache harga 20s, index MongoDB

## Collections
users, user_sessions, user_settings, analyses, predictions, trade_evaluations, provider_logs

## Test status (iteration_1)
Backend 17/19 pytest pass → 2 gagal karena timeout ingress pada crypto live analysis;
sudah difix (fetch paralel + verifikasi background) → latency turun 100s+ → ~44s, diverifikasi manual.
Frontend 100% flow yang diuji lolos.

## Backlog
- P1: Export laporan (PDF/copy penuh), grafik equity/winrate historis (recharts)
- P1: Object Storage untuk menyimpan screenshot chart permanen (saat ini file dihapus setelah analisis)
- P2: Alert killzone/news, watchlist multi-pair, multi-language
- P2: Paket Pro + payment gateway

## Bug fix 2026-06 — Login Google terpental ke /login
Root cause (2 lapis):
1. `auth_google` memakai `insert_one` pada `user_sessions` yang punya unique index
   `session_token`. Emergent bisa mengembalikan session_token yang sama untuk browser
   yang sama → DuplicateKeyError → 500 → frontend menampilkan pesan generik.
2. `AuthCallback` auto-redirect ke /login saat gagal sehingga error asli tak pernah terlihat
   dan user terjebak loop.
Fix:
- Upsert users / user_settings / user_sessions; validasi session_id kosong; error detail
  meneruskan status upstream; tidak pernah 500.
- AuthCallback: baca session_id dari hash ATAU query, retry sekali saat network error,
  tampilkan error asli (`auth-error-detail`) + tombol "COBA LOGIN LAGI" (`auth-retry-btn`),
  tanpa auto-redirect.
- Fallback Bearer: backend menerima `Authorization: Bearer <session_token>`; frontend menyimpan
  token di localStorage (`apexquant_session_token`) untuk browser mobile yang memblokir cookie httpOnly.
Verified: iteration_2.json — backend 10/10, frontend 11/11.

## Update 2026-06 — Login dihapus, identitas per-browser + bottom nav
Permintaan user: hilangkan seluruh sistem/menu login Google; simpan identitas di browser
(cookie + localStorage); user langsung masuk menu utama saat membuka website; navigasi
memakai bar di bawah seperti bar layar utama HP.

Implementasi:
- Backend: `POST /api/auth/device` — provisioning user anonim (name "Trader", email null).
  Reuse via cookie sesi yang masih valid, lalu via `device_id`, baru buat user baru.
  Sesi 365 hari + auto-renew di `get_current_user` bila sisa < 300 hari. `/api/auth/google` DIHAPUS.
  Startup menghapus unique index `email_1` dan menambah sparse index `device_id`.
- Frontend: tidak ada route /login, tidak ada AuthCallback/ProtectedRoute. `AuthProvider.bootstrap()`
  memakai token tersimpan → `/auth/me`, jika tidak ada → `POST /auth/device` dengan
  `apexquant_device_id` dari localStorage. Layout: sidebar diganti **bottom nav 5 menu**
  (ANALISIS/PREDIKSI/ARSIP/ATUR/PANDUAN) + header brand/jam + strip sesi pasar + ticker.
- Konsekuensi: data terikat pada browser. Menghapus cookie & localStorage = identitas baru
  (arsip kosong). Tidak ada sinkronisasi antar device.
Verified: iteration_3.json — backend 13/13, frontend 100%.

## Update 2026-06 — Pembulatan harga & prediksi berbasis data live
1. Pembulatan harga (`/app/backend/pricing.py`, dipakai di `analyses/live` & `analyses/upload`):
   - HALF-UP: < .50 ke bawah, >= .50 ke atas (4679.49→4679, 4679.50→4680, 77140.32→77140, 7140.78→7141)
   - Presisi per besaran harga: >=1000 → bulat; 100-1000 → 1 desimal; 10-100 → 2; 1-10 → 4; <1 → 5
     (agar XAU/BTC jadi bilangan bulat tanpa merusak pair FX seperti EURUSD)
   - Entry, SL, TP1-TP3 dijamin TIDAK ADA yang sama dan urutannya benar sesuai bias
     (BUY: SL < Entry < TP1 < TP2 < TP3; SELL sebaliknya). Pips dihitung ulang dari harga terbulat
     dengan pip size: FUTURES 1.0, XAU/XAG 0.1, pair JPY 0.01, lainnya 0.0001.
2. Prediksi kini di-grounding data live: `providers.fetch_prediction_context()` mengambil snapshot H4
   XAU/USD + EUR/USD (TwelveData) dan BTCUSDT + ETHUSDT (Binance→Bitget) beserta indikator, plus
   aliran ETF BTC/ETH dari Sosovalue; cache 300s agar aman terhadap rate limit TwelveData.
   Konteks disuntikkan ke prompt Gemini dan sumber data disimpan di `predictions.data_sources`
   serta ditampilkan sebagai badge di kartu prediksi.
Verified: iteration_4.json — 24/24 backend, frontend 100%.
