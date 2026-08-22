"""Prediction routes"""
from fastapi import APIRouter, Depends, HTTPException
from auth import get_current_user
from database import db
from models import PredictionRequest, PredictionRecord, PredictionResult, PredictionScenario, now_iso
from ai_service import gemini_generate_json, build_prediction_prompt

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


def _normalize_prediction(raw: dict) -> PredictionResult:
    scenarios = []
    for s in raw.get("scenarios", []):
        scenarios.append(PredictionScenario(
            name=s.get("name", "Scenario"),
            probability=int(s.get("probability", 33)),
            description=s.get("description", ""),
        ))
    return PredictionResult(
        summary=raw.get("summary", ""),
        market_impact=raw.get("market_impact", ""),
        sentiment=raw.get("sentiment", "NEUTRAL"),
        relevant_assets=raw.get("relevant_assets", []),
        confidence=int(raw.get("confidence", 50)),
        scenarios=scenarios,
        risk_disclaimer=raw.get("risk_disclaimer", "Analytical opinion, not financial advice."),
    )


@router.post("")
async def create_prediction(payload: PredictionRequest, user=Depends(get_current_user)):
    prompt = build_prediction_prompt(payload.question, payload.category)
    try:
        raw = await gemini_generate_json(prompt)
    except Exception as e:
        raise HTTPException(502, f"AI prediction failed: {str(e)[:200]}")

    result = _normalize_prediction(raw)
    record = PredictionRecord(
        user_id=user["user_id"],
        question=payload.question,
        category=payload.category,
        result=result,
    )
    doc = record.model_dump()
    await db.predictions.insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.get("")
async def list_predictions(user=Depends(get_current_user), limit: int = 50):
    cursor = db.predictions.find({"user_id": user["user_id"]}, {"_id": 0}).sort("created_at", -1).limit(limit)
    items = await cursor.to_list(length=limit)
    return {"items": items}


@router.get("/{prediction_id}")
async def get_prediction(prediction_id: str, user=Depends(get_current_user)):
    doc = await db.predictions.find_one({"prediction_id": prediction_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Not found")
    return doc
