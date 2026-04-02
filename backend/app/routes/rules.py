"""
Rule CRUD routes with pagination.

Includes meta endpoints for discovering available roles and permissions
dynamically (used by the Policy Builder UI).

Tag: Rules
"""

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import get_rule_management_service
from app.models.responses import success_response
from app.models.rule import PaginationParams, RuleCreate, RuleUpdate
from app.services.rule_management import RuleManagementService

router = APIRouter(prefix="/api/v1/rules", tags=["Rules"])


# ---------------------------------------------------------------------------
# Meta endpoints (must be registered BEFORE /{rule_id} to avoid conflicts)
# ---------------------------------------------------------------------------

@router.get("/meta/roles", summary="List known roles",
            description="Returns all unique roles currently defined across rules")
async def list_known_roles(
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """Return deduplicated, sorted list of roles from all rules."""
    roles = await service.get_known_roles()
    return success_response(data={"roles": roles}, message="Known roles retrieved")


@router.get("/meta/permissions", summary="List known permissions",
            description="Returns all unique permissions currently defined across rules")
async def list_known_permissions(
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """Return deduplicated, sorted list of permissions from all rules."""
    permissions = await service.get_known_permissions()
    return success_response(data={"permissions": permissions}, message="Known permissions retrieved")


# ---------------------------------------------------------------------------
# List & Create
# ---------------------------------------------------------------------------

@router.get("", summary="List rules", description="List all rules with pagination, filtering, and sorting")
async def list_rules(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc"),
    role: str | None = Query(default=None),
    enabled: bool | None = Query(default=None),
    search: str | None = Query(default=None),
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """List rules with pagination, filtering, sorting, and search."""
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
        role=role,
        enabled=enabled,
        search=search,
    )
    rules, pagination = await service.list_rules(params)
    return success_response(
        data={"rules": rules, "pagination": pagination.model_dump()},
        message="Rules retrieved successfully",
    )


@router.post("", summary="Create rule", description="Create a new policy rule", status_code=201)
async def create_rule(
    data: RuleCreate,
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """Create a new rule. Roles and permissions are validated for format only."""
    rule = await service.create_rule(data)
    return success_response(data={"rule": rule}, message="Rule created successfully", status_code=201)


# ---------------------------------------------------------------------------
# Single-rule operations (after meta routes to avoid /{rule_id} conflict)
# ---------------------------------------------------------------------------

@router.get("/{rule_id}", summary="Get rule", description="Get a single rule by ID")
async def get_rule(
    rule_id: str,
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """Retrieve a single rule by its ID."""
    rule = await service.get_rule(rule_id)
    return success_response(data={"rule": rule}, message="Rule retrieved successfully")


@router.put("/{rule_id}", summary="Update rule", description="Update an existing rule")
async def update_rule(
    rule_id: str,
    data: RuleUpdate,
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """Update fields on an existing rule."""
    rule = await service.update_rule(rule_id, data)
    return success_response(data={"rule": rule}, message="Rule updated successfully")


@router.delete("/{rule_id}", summary="Delete rule", description="Delete a rule by ID")
async def delete_rule(
    rule_id: str,
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """Delete a rule permanently."""
    await service.delete_rule(rule_id)
    return success_response(message=f"Rule '{rule_id}' deleted successfully")


@router.patch("/{rule_id}/toggle", summary="Toggle rule", description="Enable or disable a rule")
async def toggle_rule(
    rule_id: str,
    service: RuleManagementService = Depends(get_rule_management_service),
):
    """Toggle a rule's enabled/disabled state."""
    rule = await service.toggle_rule(rule_id)
    return success_response(data={"rule": rule}, message="Rule toggled successfully")
