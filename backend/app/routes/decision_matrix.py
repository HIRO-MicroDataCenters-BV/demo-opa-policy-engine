"""
Decision matrix route.

Tag: Decision Matrix
"""

from fastapi import APIRouter, Depends

from app.core.dependencies import get_decision_matrix_service
from app.models.responses import success_response
from app.services.decision_matrix import DecisionMatrixService

router = APIRouter(prefix="/api/v1", tags=["Decision Matrix"])


@router.get("/decision-matrix", summary="Get decision matrix", description="Live decision matrix showing permissions for every role")
async def get_decision_matrix(
    service: DecisionMatrixService = Depends(get_decision_matrix_service),
):
    result = await service.build_matrix()
    return success_response(data=result, message="Decision matrix generated")
