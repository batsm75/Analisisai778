"""Database helpers - MongoDB client & indexes"""
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
_client = AsyncIOMotorClient(mongo_url)
db = _client[os.environ['DB_NAME']]


async def ensure_indexes() -> None:
    await db.users.create_index("user_id", unique=True)
    await db.users.create_index("email", unique=True)
    await db.user_sessions.create_index("session_token", unique=True)
    await db.user_sessions.create_index("user_id")
    await db.user_settings.create_index("user_id", unique=True)
    await db.analyses.create_index([("user_id", 1), ("created_at", -1)])
    await db.analyses.create_index("analysis_id", unique=True)
    await db.analyses.create_index("pair")
    await db.analyses.create_index("market")
    await db.analyses.create_index("trade_status")
    await db.predictions.create_index([("user_id", 1), ("created_at", -1)])
    await db.predictions.create_index("prediction_id", unique=True)
    await db.analysis_jobs.create_index("job_id", unique=True)
    await db.analysis_jobs.create_index([("user_id", 1), ("created_at", -1)])


def close_client() -> None:
    _client.close()
