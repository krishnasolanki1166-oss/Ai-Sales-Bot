from fastapi import APIRouter

from api import analytics, calls, emails, gmail, leads, outreach, tasks

api_router = APIRouter(prefix="/api")
api_router.include_router(leads.router)
api_router.include_router(gmail.router)
api_router.include_router(emails.router)
api_router.include_router(calls.router)
api_router.include_router(tasks.router)
api_router.include_router(analytics.router)
api_router.include_router(outreach.router)
