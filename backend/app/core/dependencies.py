"""
Dependency injection wiring for FastAPI.

THIS IS THE SINGLE PLACE to swap implementations:
  - OPA -> Cedar: change get_policy_engine()
  - JSON -> Database: change get_rule_repository()
  - Permission-based -> RBAC: change get_rego_strategy()
"""

from functools import lru_cache

from app.adapters.opa_adapter import OpaAdapter
from app.config import settings
from app.repositories.json_rule_repository import JsonRuleRepository
from app.services.decision_matrix import DecisionMatrixService
from app.services.policy_deployer import PolicyDeployerService
from app.services.policy_evaluation import PolicyEvaluationService
from app.services.rego_generator import (
    PermissionBasedRegoStrategy,
    RegoGenerationStrategy,
)
from app.services.rule_management import RuleManagementService


# --- Adapter layer ---

@lru_cache
def get_policy_engine() -> OpaAdapter:
    """Get the policy engine adapter. Swap here to switch engines."""
    return OpaAdapter(settings)


@lru_cache
def get_rule_repository() -> JsonRuleRepository:
    """Get the rule repository. Swap here to switch storage."""
    return JsonRuleRepository(settings.policies_dir)


@lru_cache
def get_rego_strategy() -> RegoGenerationStrategy:
    """Get the Rego generation strategy. Swap here for RBAC/ABAC."""
    return PermissionBasedRegoStrategy()


# --- Service layer ---

def get_policy_evaluation_service() -> PolicyEvaluationService:
    return PolicyEvaluationService(engine=get_policy_engine())


def get_rule_management_service() -> RuleManagementService:
    return RuleManagementService(repository=get_rule_repository())


def get_policy_deployer_service() -> PolicyDeployerService:
    return PolicyDeployerService(
        engine=get_policy_engine(),
        repository=get_rule_repository(),
        rego_strategy=get_rego_strategy(),
        policies_dir=settings.policies_dir,
    )


def get_decision_matrix_service() -> DecisionMatrixService:
    return DecisionMatrixService(engine=get_policy_engine(), repository=get_rule_repository())
