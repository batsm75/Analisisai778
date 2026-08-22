"""Route prediksi & analisis berita"""
from fastapi import APIRouter, Depends, HTTPException
from auth import get_current_user
from database import db
from models import PredictionRequest
from analysis_core import run_prediction

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


@router.post("")
async def create_prediction(payload: PredictionRequest, user=Depends(get_current_user)):
    try:
        return await run_prediction(user["user_id"], payload.question, payload.category)
    except Exception as e:
        raise HTTPException(502, f"Prediksi AI gagal: {str(e)[:200]}")


@router.get("")
async def list_predictions(user=Depends(get_current_user), limit: int = 50):
    cursor = db.predictions.find({"user_id": user["user_id"]}, {"_id": 0}).sort("created_at", -1).limit(limit)
    items = await cursor.to_list(length=limit)
    return {"items": items}


@router.get("/{prediction_id}")
async def get_prediction(prediction_id: str, user=Depends(get_current_user)):
    doc = await db.predictions.find_one({"prediction_id": prediction_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Tidak ditemukan")
    return doc
