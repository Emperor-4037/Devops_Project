"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from agent.config import get_settings
from agent.routers import dashboard, health, webhook
from agent.services import audit


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logging.basicConfig(level=settings.LOG_LEVEL)
    audit.init_db(settings.DB_PATH)
    yield


app = FastAPI(title="Agentic AIOps", lifespan=lifespan)
app.include_router(health.router)
app.include_router(webhook.router)
app.include_router(dashboard.router)
