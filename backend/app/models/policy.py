"""
Pydantic models for policy evaluation requests and responses.
"""

from pydantic import BaseModel, Field


class PolicyEvaluationRequest(BaseModel):
    name: str = Field(..., min_length=1, description="User's full name")
    email: str = Field(..., min_length=1, description="User's email address")
    role: str = Field(..., min_length=1, description="User's role (catalog_owner, catalog_creator, catalog_consumer)")
    institute: str = Field(..., min_length=1, description="User's institute identifier")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "name": "John Doe",
                    "email": "user@uva.nl",
                    "role": "catalog_owner",
                    "institute": "uva",
                }
            ]
        }
    }


class PolicyEvaluationResult(BaseModel):
    permissions: list[str] = []
