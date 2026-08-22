"""Emergent Object Storage wrapper for chart screenshots."""
import os
import uuid
import base64
import logging
import requests
from typing import Optional, Tuple

logger = logging.getLogger("apexquant.storage")

STORAGE_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
STORAGE_URL = STORAGE_BASE.rstrip("/") + "/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
APP_NAME = "apexquant"

_storage_key: Optional[str] = None


def init_storage(force: bool = False) -> Optional[str]:
    global _storage_key
    if _storage_key and not force:
        return _storage_key
    try:
        resp = requests.post(f"{STORAGE_URL}/init", json={"emergent_key": EMERGENT_KEY}, timeout=30)
        resp.raise_for_status()
        _storage_key = resp.json()["storage_key"]
        logger.info("Object storage initialized")
        return _storage_key
    except Exception as e:
        logger.warning(f"Object storage init failed: {e}")
        _storage_key = None
        return None


def put_bytes(path: str, data: bytes, content_type: str) -> Optional[dict]:
    key = init_storage()
    if not key:
        return None
    try:
        r = requests.put(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key, "Content-Type": content_type},
            data=data,
            timeout=120,
        )
        if r.status_code == 404:
            init_storage(force=True)
            key = _storage_key
            if not key:
                return None
            r = requests.put(
                f"{STORAGE_URL}/objects/{path}",
                headers={"X-Storage-Key": key, "Content-Type": content_type},
                data=data,
                timeout=120,
            )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.warning(f"put_bytes failed for {path}: {e}")
        return None


def get_bytes(path: str) -> Optional[Tuple[bytes, str]]:
    key = init_storage()
    if not key:
        return None
    try:
        r = requests.get(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key},
            timeout=60,
        )
        if r.status_code == 404:
            init_storage(force=True)
            key = _storage_key
            if not key:
                return None
            r = requests.get(
                f"{STORAGE_URL}/objects/{path}",
                headers={"X-Storage-Key": key},
                timeout=60,
            )
        r.raise_for_status()
        return r.content, r.headers.get("Content-Type", "application/octet-stream")
    except Exception as e:
        logger.warning(f"get_bytes failed for {path}: {e}")
        return None


def upload_chart_b64(user_id: str, b64_str: str, ext: str = "png") -> Optional[str]:
    """Decode base64 and upload. Returns storage path or None on failure."""
    if not b64_str:
        return None
    try:
        if b64_str.startswith("data:"):
            header, b64_str = b64_str.split(",", 1)
        raw = base64.b64decode(b64_str)
    except Exception as e:
        logger.warning(f"Bad base64: {e}")
        return None
    ext = (ext or "png").lower().strip(".")
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(ext, "image/png")
    path = f"{APP_NAME}/charts/{user_id}/{uuid.uuid4().hex}.{ext}"
    result = put_bytes(path, raw, mime)
    if result:
        return result.get("path", path)
    return None
