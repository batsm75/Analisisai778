"""Settings routes"""
from fastapi import APIRouter, Depends, HTTPException
from auth import get_current_user
from database import db
from models import UserSettings, SettingsUpdate, now_iso

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
async def get_settings(user=Depends(get_current_user)):
    doc = await db.user_settings.find_one({"user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        s = UserSettings(user_id=user["user_id"])
        await db.user_settings.insert_one(s.model_dump())
        return s.model_dump()
    return doc


@router.put("")
async def update_settings(payload: SettingsUpdate, user=Depends(get_current_user)):
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updates["updated_at"] = now_iso()
    await db.user_settings.update_one(
        {"user_id": user["user_id"]},
        {"$set": updates},
        upsert=True,
    )
    doc = await db.user_settings.find_one({"user_id": user["user_id"]}, {"_id": 0})
    return doc
