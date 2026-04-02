"""
Health check route.

Tag: Health
"""

from fastapi import APIRouter, Depends

from app.adapters.opa_adapter import OpaAdapter
from app.config import settings
from app.core.dependencies import get_policy_engine
from app.models.responses import success_response

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Health check", description="Service and policy engine health status")
async def health_check(
    engine: OpaAdapter = Depends(get_policy_engine),
):
    opa_ok = await engine.health_check()
    return success_response(
        data={
            "service": "ok",
            "policy_engine": "ok" if opa_ok else "unreachable",
            "version": settings.app_version,
        },
        message="Service is healthy" if opa_ok else "Service degraded: policy engine unreachable",
    )
