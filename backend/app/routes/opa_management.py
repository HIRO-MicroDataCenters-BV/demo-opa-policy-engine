"""
OPA management proxy routes.

Tag: OPA Management
"""

from fastapi import APIRouter, Depends

from app.adapters.opa_adapter import OpaAdapter
from app.core.dependencies import get_policy_engine
from app.models.responses import success_response

router = APIRouter(prefix="/api/v1/opa", tags=["OPA Management"])


@router.get("/policies", summary="List OPA policies", description="List all policies currently loaded in OPA")
async def list_opa_policies(
    engine: OpaAdapter = Depends(get_policy_engine),
):
    policies = await engine.list_policies()
    return success_response(data={"policies": policies}, message="OPA policies retrieved")


@router.delete("/policies/{policy_id}", summary="Delete OPA policy", description="Remove a policy from OPA")
async def delete_opa_policy(
    policy_id: str,
    engine: OpaAdapter = Depends(get_policy_engine),
):
    deleted = await engine.delete_policy(policy_id)
    msg = f"Policy '{policy_id}' deleted" if deleted else f"Policy '{policy_id}' not found"
    return success_response(message=msg)


@router.get("/health", summary="OPA health", description="Check if OPA is reachable")
async def opa_health(
    engine: OpaAdapter = Depends(get_policy_engine),
):
    healthy = await engine.health_check()
    return success_response(
        data={"engine": "opa", "healthy": healthy},
        message="OPA is healthy" if healthy else "OPA is unreachable",
    )
