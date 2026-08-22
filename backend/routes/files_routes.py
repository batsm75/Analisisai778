"""File download route — proxies Emergent Object Storage with auth."""
from fastapi import APIRouter, HTTPException, Response, Query, Header
from typing import Optional
from datetime import datetime, timezone
from database import db
from storage import get_bytes

router = APIRouter(prefix="/api/files", tags=["files"])


async def _resolve_user_from_query_token(auth: Optional[str]) -> Optional[dict]:
    if not auth:
        return None
    session = await db.user_sessions.find_one({"session_token": auth}, {"_id": 0})
    if not session:
        return None
    expires_at = session["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        return None
    return await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0})


@router.get("/{path:path}")
async def download_file(
    path: str,
    auth: Optional[str] = Query(default=None),
    session_token: Optional[str] = Header(default=None, alias="Cookie"),
):
    # Extract session_token from cookie header if not in query
    token = auth
    if not token and session_token:
        for kv in session_token.split(";"):
            kv = kv.strip()
            if kv.startswith("session_token="):
                token = kv.split("=", 1)[1]
                break
    user = await _resolve_user_from_query_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # Verify the file belongs to this user (path pattern: apexquant/charts/{user_id}/{uuid}.ext)
    parts = path.split("/")
    if len(parts) < 4 or parts[0] != "apexquant" or parts[1] != "charts":
        raise HTTPException(status_code=403, detail="Forbidden")
    if parts[2] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    result = get_bytes(path)
    if not result:
        raise HTTPException(status_code=404, detail="File not found")
    data, ctype = result
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "private, max-age=3600"})
