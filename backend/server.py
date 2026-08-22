"""ApexQuant Elite FX & Futures Terminal - FastAPI backend."""
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pathlib import Path
import os
import logging

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from database import ensure_indexes, close_client
from auth import auth_router
from routes.settings_routes import router as settings_router
from routes.analyses_routes import router as analyses_router
from routes.history_routes import router as history_router
from routes.dashboard_routes import router as dashboard_router
from routes.predictions_routes import router as predictions_router
from routes.market_routes import router as market_router
from routes.files_routes import router as files_router
from storage import init_storage

app = FastAPI(title="ApexQuant Elite Terminal", version="1.0.0")

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("apexquant")


@app.get("/api/")
async def root():
    return {"service": "ApexQuant Elite Terminal", "status": "online"}


app.include_router(auth_router)
app.include_router(settings_router)
app.include_router(analyses_router)
app.include_router(history_router)
app.include_router(dashboard_router)
app.include_router(predictions_router)
app.include_router(market_router)
app.include_router(files_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origin_regex=".*",
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


@app.on_event("startup")
async def _startup():
    try:
        await ensure_indexes()
        logger.info("Mongo indexes ensured")
    except Exception as e:
        logger.error(f"Index ensure failed: {e}")
    try:
        init_storage()
    except Exception as e:
        logger.warning(f"Storage init failed: {e}")


@app.on_event("shutdown")
async def _shutdown():
    close_client()
