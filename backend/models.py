"""Pydantic models for ApexQuant"""
from datetime import datetime, timezone
from typing import List, Optional, Literal, Any, Dict
from pydantic import BaseModel, Field, ConfigDict
import uuid


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    email: str
    name: str
    picture: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)


class UserSession(BaseModel):
    user_id: str
    session_token: str
    expires_at: str
    created_at: str = Field(default_factory=now_iso)


class UserSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    trading_mode: Literal["Scalping", "Intraday", "Swing"] = "Intraday"
    analysis_style: Literal["Aggressive", "Balanced", "Standard"] = "Balanced"
    rr_ratio: float = 2.0
    tp_levels: int = 3
    risk_percent: float = 1.0
    leverage: int = 10
    ai_persona: Literal["Sniper", "Institutional", "Quant", "Macro"] = "Institutional"
    dashboard_mode: Literal["Pulse", "Momentum", "Titan"] = "Pulse"
    analysis_methods: List[str] = Field(default_factory=lambda: ["SMC", "ICT", "PriceAction"])
    favorite_pairs: List[str] = Field(default_factory=lambda: ["BTCUSDT", "ETHUSDT", "EURUSD", "XAUUSD"])
    refresh_interval_sec: int = 60
    telegram_chat_id: Optional[str] = None
    telegram_alerts_enabled: bool = False
    telegram_alert_threshold: int = 80
    updated_at: str = Field(default_factory=now_iso)


class SettingsUpdate(BaseModel):
    trading_mode: Optional[str] = None
    analysis_style: Optional[str] = None
    rr_ratio: Optional[float] = None
    tp_levels: Optional[int] = None
    risk_percent: Optional[float] = None
    leverage: Optional[int] = None
    ai_persona: Optional[str] = None
    dashboard_mode: Optional[str] = None
    analysis_methods: Optional[List[str]] = None
    favorite_pairs: Optional[List[str]] = None
    refresh_interval_sec: Optional[int] = None
    telegram_chat_id: Optional[str] = None
    telegram_alerts_enabled: Optional[bool] = None
    telegram_alert_threshold: Optional[int] = None


class TakeProfit(BaseModel):
    level: int
    price: float
    percent_close: Optional[float] = None


class TradingSetup(BaseModel):
    bias: Literal["BUY", "SELL", "NEUTRAL"]
    entry_zone: List[float]
    stop_loss: float
    take_profits: List[TakeProfit]
    risk_reward: float
    confidence: int  # 0-100
    market_structure: str
    technical_reasoning: str
    fundamental_context: str
    invalidation: str
    risk_warning: str
    verification_notes: Optional[str] = None


class AnalysisRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    analysis_id: str = Field(default_factory=lambda: f"an_{uuid.uuid4().hex[:14]}")
    user_id: str
    market: Literal["crypto", "fx"]
    pair: str
    mode: Literal["Scalping", "Intraday", "Swing"]
    source: Literal["upload", "live"]
    trade_status: Literal["Win", "Loss", "BreakEven", "Pending"] = "Pending"
    setup: TradingSetup
    inputs: Dict[str, Any] = Field(default_factory=dict)
    chart_paths: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    loss_postmortem: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)


class UploadRequest(BaseModel):
    market: Literal["crypto", "fx"]
    pair: str
    mode: Literal["Scalping", "Intraday", "Swing"]
    images_b64: List[str]  # 1-3 base64 images
    timeframes: List[str] = Field(default_factory=lambda: ["H4", "H1", "M15"])
    risk_percent: float = 1.0
    leverage: int = 10
    rr_ratio: float = 2.0
    tp_levels: int = 3
    ai_persona: str = "Institutional"
    analysis_methods: List[str] = Field(default_factory=lambda: ["SMC", "PriceAction"])


class LiveRequest(BaseModel):
    market: Literal["crypto", "fx"]
    pair: str
    mode: Literal["Scalping", "Intraday", "Swing"]
    timeframe: str = "1h"
    risk_percent: float = 1.0
    leverage: int = 10
    rr_ratio: float = 2.0
    tp_levels: int = 3
    ai_persona: str = "Institutional"
    analysis_methods: List[str] = Field(default_factory=lambda: ["SMC", "PriceAction"])


class MarketSignal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    signal_id: str = Field(default_factory=lambda: f"sig_{uuid.uuid4().hex[:10]}")
    pair: str
    market: Literal["crypto", "fx"]
    signal: Literal["BUY", "SELL", "NEUTRAL"]
    confidence: int
    price: float
    change_24h: float
    reason: str
    momentum: str
    institutional_activity: str
    mode: str
    created_at: str = Field(default_factory=now_iso)


class PredictionRequest(BaseModel):
    question: str
    category: Literal["macro", "geopolitics", "finance", "sentiment"] = "macro"


class PredictionScenario(BaseModel):
    name: str
    probability: int
    description: str


class PredictionResult(BaseModel):
    summary: str
    market_impact: str
    sentiment: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    relevant_assets: List[str]
    confidence: int
    scenarios: List[PredictionScenario]
    risk_disclaimer: str


class PredictionRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    prediction_id: str = Field(default_factory=lambda: f"pr_{uuid.uuid4().hex[:14]}")
    user_id: str
    question: str
    category: str
    result: PredictionResult
    created_at: str = Field(default_factory=now_iso)


class TradeStatusUpdate(BaseModel):
    status: Literal["Win", "Loss", "BreakEven", "Pending"]
    notes: Optional[str] = None
