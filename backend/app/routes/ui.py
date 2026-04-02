"""
UI serving route — serves the modular single-page dashboard.

The root path (/) serves ``index.html`` which loads ES module scripts
from ``/static/js/`` and styles from ``/static/css/``.  Static file
mounting is handled in ``main.py``.

Tag: (not tagged in Swagger)
"""

import pathlib

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(include_in_schema=False)

_INDEX_PATH = pathlib.Path("/app/frontend/index.html")
_DASHBOARD_PATH = pathlib.Path("/app/frontend/dashboard.html")


@router.get("/", response_class=HTMLResponse)
async def dashboard():
    """Serve the policy engine dashboard (modular index.html with fallback)."""
    if _INDEX_PATH.exists():
        return _INDEX_PATH.read_text(encoding="utf-8")
    if _DASHBOARD_PATH.exists():
        return _DASHBOARD_PATH.read_text(encoding="utf-8")
    return HTMLResponse("<h1>Dashboard not found</h1>", status_code=404)
