"""
Policy Engine — FastAPI Application Factory

Standalone policy-as-code microservice.
Integrated services call POST /api/v1/policies/evaluate to get permissions.
"""

import asyncio
import logging
import pathlib
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.core.dependencies import get_policy_deployer_service, get_policy_engine
from app.core.exceptions import PolicyEngineError
from app.models.responses import error_response
from app.routes import decision_matrix, health, opa_management, policy, rules, ui

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("policy_engine")


# ---------------------------------------------------------------------------
# Lifespan — startup/shutdown
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Push seed policies to OPA on startup."""
    logger.info("Policy Engine starting (v%s)...", settings.app_version)

    # Wait for OPA to be ready
    engine = get_policy_engine()
    for attempt in range(30):
        if await engine.health_check():
            logger.info("Policy engine (OPA) is ready")
            break
        logger.info("Waiting for policy engine... (attempt %d/30)", attempt + 1)
        await asyncio.sleep(1)
    else:
        logger.error("Policy engine not ready after 30s — starting without policies")
        yield
        return

    # Deploy seed policies
    deployer = get_policy_deployer_service()
    await deployer.startup_deploy()
    logger.info("Policy Engine ready")

    yield

    logger.info("Policy Engine shutting down")


# ---------------------------------------------------------------------------
# App creation
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Policy Engine",
    description="Standalone policy-as-code microservice. "
    "Evaluates user permissions based on role and institute using OPA.",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Exception handlers — unified error responses
# ---------------------------------------------------------------------------

@app.exception_handler(PolicyEngineError)
async def policy_engine_error_handler(request: Request, exc: PolicyEngineError):
    """Handle all custom policy engine exceptions."""
    details = []
    if hasattr(exc, "field") and exc.field:
        details.append({
            "field": exc.field,
            "value": getattr(exc, "value", ""),
            "reason": exc.message,
        })
    if hasattr(exc, "rule_id"):
        details.append({
            "field": "rule_id",
            "value": exc.rule_id,
            "reason": exc.message,
        })
    if hasattr(exc, "existing_rule_id") and exc.existing_rule_id:
        details.append({
            "field": "existing_rule_id",
            "value": exc.existing_rule_id,
            "reason": exc.message,
        })

    body = error_response(
        code=exc.code,
        message=exc.message,
        status_code=exc.status_code,
        details=details if details else [{"field": "general", "reason": exc.message}],
    )
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(Exception)
async def general_error_handler(request: Request, exc: Exception):
    """Catch-all for unhandled exceptions."""
    logger.exception("Unhandled exception: %s", exc)
    body = error_response(
        code="INTERNAL_ERROR",
        message="An unexpected error occurred",
        status_code=500,
        details=[{"field": "general", "reason": str(exc)}],
    )
    return JSONResponse(status_code=500, content=body)


# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------

app.include_router(policy.router)
app.include_router(rules.router)
app.include_router(decision_matrix.router)
app.include_router(opa_management.router)
app.include_router(health.router)
app.include_router(ui.router)

# ---------------------------------------------------------------------------
# Static files — CSS & JS modules served from /static/
# ---------------------------------------------------------------------------

_frontend_dir = pathlib.Path("/app/frontend")
if _frontend_dir.is_dir():
    app.mount("/static", StaticFiles(directory=str(_frontend_dir)), name="static")
