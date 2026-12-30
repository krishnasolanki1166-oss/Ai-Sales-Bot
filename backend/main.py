import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agents.planner import Planner
from api.router import api_router
from config import get_settings
from database import init_db
from utils.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name, version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

planner = Planner()


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    logger.info("Database initialized")


class AnalyzeRequest(BaseModel):
    business: str = Field(..., min_length=1, examples=["Home Loans"])


@app.get("/")
def home() -> dict:
    return {
        "message": "Ghost Operator AI — Lead Outreach & Wire Intelligence",
        "docs": "/docs",
        "dashboard": "http://localhost:5173",
    }


@app.post("/analyze")
def analyze(request: AnalyzeRequest) -> dict:
    business = request.business.strip()
    if not business:
        raise HTTPException(status_code=400, detail="business is required")
    return planner.process(business)


app.include_router(api_router)
