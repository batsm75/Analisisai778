"""History routes"""
from fastapi import APIRouter, Depends, Query
from typing import Optional, List
from auth import get_current_user
from database import db

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
async def list_history(
    user=Depends(get_current_user),
    market: Optional[str] = None,
    pair: Optional[str] = None,
    status: Optional[str] = None,
    mode: Optional[str] = None,
    limit: int = 100,
    skip: int = 0,
):
    q = {"user_id": user["user_id"]}
    if market: q["market"] = market
    if pair: q["pair"] = pair
    if status: q["trade_status"] = status
    if mode: q["mode"] = mode
    cursor = db.analyses.find(q, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit)
    items = await cursor.to_list(length=limit)
    total = await db.analyses.count_documents(q)
    return {"items": items, "total": total}


@router.get("/stats")
async def history_stats(user=Depends(get_current_user)):
    q = {"user_id": user["user_id"]}
    total = await db.analyses.count_documents(q)
    win = await db.analyses.count_documents({**q, "trade_status": "Win"})
    loss = await db.analyses.count_documents({**q, "trade_status": "Loss"})
    bep = await db.analyses.count_documents({**q, "trade_status": "BreakEven"})
    pending = await db.analyses.count_documents({**q, "trade_status": "Pending"})
    closed = win + loss + bep
    win_rate = round((win / closed * 100), 1) if closed else 0
    # Per mode
    per_mode = {}
    for m in ["Scalping", "Intraday", "Swing"]:
        c = await db.analyses.count_documents({**q, "mode": m})
        w = await db.analyses.count_documents({**q, "mode": m, "trade_status": "Win"})
        cl = await db.analyses.count_documents({**q, "mode": m, "trade_status": {"$in": ["Win", "Loss", "BreakEven"]}})
        per_mode[m] = {"total": c, "wins": w, "win_rate": round((w / cl * 100), 1) if cl else 0}
    return {
        "total": total, "win": win, "loss": loss, "break_even": bep, "pending": pending,
        "win_rate": win_rate, "per_mode": per_mode,
    }


@router.delete("/{analysis_id}")
async def delete_analysis(analysis_id: str, user=Depends(get_current_user)):
    r = await db.analyses.delete_one({"analysis_id": analysis_id, "user_id": user["user_id"]})
    return {"deleted": r.deleted_count}
