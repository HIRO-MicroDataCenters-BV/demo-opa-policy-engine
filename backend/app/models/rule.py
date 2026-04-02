"""
Pydantic models for rule CRUD operations.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RuleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Rule display name")
    description: str = Field(default="", max_length=500)
    role: str = Field(..., description="Target role for this rule")
    permissions: list[str] = Field(..., min_length=1, description="Permissions granted by this rule")
    enabled: bool = Field(default=True)

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "name": "Catalog Owner Full Access",
                    "description": "Full permissions including cross-node capabilities",
                    "role": "catalog_owner",
                    "permissions": [
                        "catalog:read",
                        "catalog:create",
                        "catalog:update",
                        "catalog:delete",
                        "decentralized-search:execute",
                        "federated-learning:execute",
                    ],
                    "enabled": True,
                }
            ]
        }
    }


class RuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    role: str | None = None
    permissions: list[str] | None = None
    enabled: bool | None = None


class RuleResponse(BaseModel):
    id: str
    name: str
    description: str = ""
    role: str
    permissions: list[str]
    enabled: bool = True
    created_at: datetime
    updated_at: datetime


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=50)
    sort_by: Literal["created_at", "updated_at", "name", "role"] = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"
    role: str | None = None
    enabled: bool | None = None
    search: str | None = None


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int
    has_next: bool
    has_previous: bool
