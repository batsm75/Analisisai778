// Konstanta bersama frontend ApexQuant

export const MODE_TFS = {
  Scalping: ["M5", "M15", "M30"],
  Intraday: ["M15", "H1", "H4"],
  Swing: ["H1", "H4", "D1"],
};

export const MODES = ["Scalping", "Intraday", "Swing"];
export const MODE_LABEL = { Scalping: "SCALPING", Intraday: "INTRADAY", Swing: "SWING" };

export const PERSONAS = ["Sniper", "Institutional", "Quant", "Macro"];

// Daftar metode analisis yang bisa dipilih (dikirim ke AI sebagai fokus analisis)
export const ANALYSIS_METHODS = [
  "SMC",
  "ICT",
  "PriceAction",
  "Wyckoff",
  "Elliott",
  "Volume Profile",
  "FVG",
  "Liquidity Sweep",
  "Order Block",
  "Whale Activity Tracking",
  "Multi Time Frame (MTF)",
  "Fake Breakout Filter",
  "Real-Time Volatility Mapping",
  "Premium Liquidity Trap System",
  "Precision Timing Entry Model",
  "High Accuracy Range Mapping",
  "Institutional Range Sweep",
  "Macroeconomic Flow Analysis",
  "Central Bank Policy Divergence",
  "Interest Rate Cycle Forecasting",
  "NFP/CPI Volatility Matrix",
  "Institutional News Order Routing",
  "Retail Sentiment Contrarian",
  "Dark Pool Block Trade Tracking",
  "Algorithmic Order Imbalance",
  "Harmonic Patterns (Gartley, Bat, Butterfly)",
];
