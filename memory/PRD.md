# ApexQuant Elite FX & Futures Terminal — PRD

## Original Problem Statement
Web app analisis trading berbasis AI untuk trader crypto futures dan forex, yang menghasilkan setup, sinyal, insight pasar, serta evaluasi historis tanpa melakukan eksekusi order otomatis. Bloomberg-terminal aesthetic dengan aksen amber/gold.

## Architecture
- **Frontend**: React 19 + React Router 7 + Tailwind + Chivo / JetBrains Mono fonts + Sonner toasts + lucide-react icons
- **Backend**: FastAPI + Motor (async MongoDB) + emergentintegrations (Gemini)
- **Auth**: Emergent-managed Google OAuth with 7-day session cookies (httpOnly, secure, samesite=none)
- **Database**: MongoDB collections — users, user_sessions, user_settings, analyses, predictions, market_signals
- **AI Stack**: Gemini 2.5 Pro (primary, via Emergent LLM key) + DeepSeek chat (verifier)
- **Data Providers**: Binance (crypto, geo-blocked in this cluster → falls back), Bitget V2 (crypto fallback), TwelveData (FX/XAU), Sosovalue (BTC/ETH ETF & on-chain)

## User Personas
- Active crypto futures / forex traders
- Technical analysts (SMC / ICT / Wyckoff / Elliott)
- Beginners to intermediate traders needing setup explanations
- Data-driven traders combining technical + fundamental + sentiment

## Core Requirements (static)
1. Google OAuth login with protected routes
2. AI Trading Setup (Upload Chart 1-3 images OR Live Data via Binance/Bitget/TwelveData)
3. Market Insider Dashboard (Pulse / Momentum / Titan) with session tracker + killzones
4. Prediction & News Analysis (Gemini with structured JSON output)
5. History & Trade Evaluation (win/loss/BE/pending) + loss post-mortem
6. Settings & personalization
7. Zero order execution — analysis only

## What's Been Implemented (2026-08-22)
- ✅ Google OAuth login via Emergent Auth + session_token cookie + /api/auth/me + logout
- ✅ Sidebar layout with ticker marquee + market session bar + terminal footer
- ✅ Dashboard: signal cards, filters (market/signal/min-confidence), Pulse/Momentum/Titan modes, session + killzones tracker, auto-refresh every 90s, in-memory 90s cache
- ✅ AI Analyze page: Upload Chart (3 slots, timeframe picker per slot) + Live Data mode (timeframe select), full parameter panel (mode/risk/leverage/RR/TP/persona/methods)
- ✅ Result page: Bias, R:R, confidence bar, entry/SL/TP table, market structure, technical + fundamental context, invalidation, DeepSeek verification notes, status buttons (Win/Loss/BE/Pending), notes editor, loss post-mortem generator, **TradingView Advanced Chart embed**, **uploaded chart references pulled from Object Storage**
- ✅ Prediction page: category tabs (macro/geo/finance/sentiment), question input, structured Gemini output, **TradingView Economic Calendar sidebar**, prediction history
- ✅ History page: filter chips (status/market/mode), performance stats (win_rate/per-mode/totals), table with view/delete actions
- ✅ Settings page: trading defaults, AI persona, dashboard mode, analysis methods, favorite pairs, refresh interval, **Telegram Alerts config (chat_id + threshold + on/off + test button)**
- ✅ Backend routes /api/{auth,settings,analyses,history,dashboard,predictions,market,files} + /api/settings/telegram/test
- ✅ Indicators: EMA(20/50/200), RSI14, ATR14, MACD(12/26/9)
- ✅ Provider adapters with Binance → Bitget V2 fallback, TwelveData for FX, Sosovalue (BTC/ETH) optional
- ✅ **Emergent Object Storage integration** for chart screenshot persistence (via /api/files/{path})
- ✅ **Telegram Bot alerts** for Titan-mode BUY/SELL signals ≥ threshold on user's favorite pairs (30-min dedup per pair)
- ✅ All backend tests passing: 18/18 iter1 + 15/15 iter2 (100%)

## Prioritized Backlog
### P0
- [x] Emergent Google Auth
- [x] AI setup Upload + Live
- [x] Market Insider dashboard
- [x] History + Stats + Post-mortem
- [x] Prediction
- [x] Settings

### P1 (Next)
- TradingView chart widget embed on Result & Dashboard
- TradingView Economic Calendar widget
- Persistence of chart screenshots via Emergent Object Storage
- Pair search + custom watchlist in dashboard filter
- Real-time WebSocket price stream for tickers

### P2
- Telegram / Email alerts on high-confidence signals
- Backtesting engine over historical klines
- PDF/CSV export of History
- Multi-language (Indonesian + English)
- Stripe-based Pro tier

## Known Limitations
- Binance API geo-blocked in this cluster region → crypto data flows through Bitget V2 fallback (works, single point of failure)
- Signal cache is per-process (not shared across replicas)
- No rate limiting on AI endpoints (potential LLM key burn under abuse)
