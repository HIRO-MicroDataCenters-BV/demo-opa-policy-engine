"""
Policy evaluation and deployment routes.

Tag: Policy Evaluation
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.dependencies import get_policy_deployer_service, get_policy_evaluation_service
from app.models.policy import PolicyEvaluationRequest
from app.models.responses import success_response
from app.services.policy_deployer import PolicyDeployerService
from app.services.policy_evaluation import PolicyEvaluationService

router = APIRouter(prefix="/api/v1/policies", tags=["Policy Evaluation"])


class PreviewRequest(BaseModel):
    """Optional body for the preview endpoint.

    When ``rules`` is provided the Rego is generated from those rules
    instead of the saved manifest — useful for live-previewing unsaved
    edits in the Policy Builder.
    """

    rules: list[dict] | None = None


@router.post("/evaluate", summary="Evaluate policy",
             description="Evaluate user permissions based on role and institute")
async def evaluate_policy(
    request: PolicyEvaluationRequest,
    service: PolicyEvaluationService = Depends(get_policy_evaluation_service),
):
    """Evaluate a user's permissions based on their role and institute."""
    result = await service.evaluate(request)
    return success_response(data=result, message="Policy evaluated successfully")


@router.post("/deploy", summary="Deploy policies to OPA",
             description="Generate Rego and push to the policy engine")
async def deploy_policies(
    service: PolicyDeployerService = Depends(get_policy_deployer_service),
):
    """Full deploy: generate Rego from saved rules, push to OPA, update manifest."""
    result = await service.deploy()
    return success_response(data=result, message="Policies deployed successfully")


@router.post("/preview", summary="Preview generated Rego",
             description="Preview Rego from saved rules, or pass custom rules in the body for live preview")
async def preview_rego(
    body: PreviewRequest | None = None,
    service: PolicyDeployerService = Depends(get_policy_deployer_service),
):
    """Generate a Rego preview without deploying.

    If ``rules`` is provided in the request body, those rules are used
    for generation (live editor preview).  Otherwise the saved manifest
    rules are used.
    """
    rules = body.rules if body and body.rules is not None else None
    rego = await service.preview(rules=rules)
    return success_response(data={"rego": rego}, message="Rego preview generated")
