"""Dashboard page and read-only JSON APIs over the audit trail."""
from pathlib import Path

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from agent.config import get_settings
from agent.services import audit

router = APIRouter()

INDEX_PATH = Path(__file__).resolve().parents[1] / "static" / "index.html"


@router.get("/api/audit")
def api_audit(limit: int = Query(50, ge=1, le=500)) -> dict:
    return {"items": audit.list_recent(get_settings().DB_PATH, limit)}


@router.get("/api/summary")
def api_summary() -> dict:
    return audit.summary(get_settings().DB_PATH)


@router.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(INDEX_PATH, media_type="text/html")
