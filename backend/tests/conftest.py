"""
Shared test fixtures for unit and integration tests.

Provides:
  - Mock policy engine adapter (no OPA dependency)
  - In-memory rule repository (no file I/O)
  - FastAPI test client
"""

import tempfile
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.constants import DEFAULT_ROLE_PERMISSIONS

# ---------------------------------------------------------------------------
# Mock Policy Engine (replaces OPA in tests)
# ---------------------------------------------------------------------------


class MockPolicyEngine:
    """In-memory policy engine that mimics OPA behavior."""

    def __init__(self):
        self._policies: dict[str, str] = {}
        self._healthy = True
        # Simulate the decision logic from Rego
        self._role_permissions = dict(DEFAULT_ROLE_PERMISSIONS)

    async def evaluate(self, input_data: dict) -> dict:
        role = input_data.get("role", "")
        permissions = self._role_permissions.get(role, [])
        return {"permissions": list(permissions)}

    async def push_policy(self, policy_id: str, policy_content: str) -> bool:
        self._policies[policy_id] = policy_content
        return True

    async def list_policies(self) -> list[dict]:
        return [{"id": pid, "raw": content} for pid, content in self._policies.items()]

    async def delete_policy(self, policy_id: str) -> bool:
        if policy_id in self._policies:
            del self._policies[policy_id]
            return True
        return False

    async def health_check(self) -> bool:
        return self._healthy

    def set_unhealthy(self):
        self._healthy = False

    def set_healthy(self):
        self._healthy = True


# ---------------------------------------------------------------------------
# In-memory Rule Repository
# ---------------------------------------------------------------------------


class InMemoryRuleRepository:
    """In-memory rule storage for testing (no file I/O)."""

    def __init__(self, initial_rules: list[dict] | None = None):
        self._manifest = {
            "version": 1,
            "last_deployed": None,
            "rules": list(initial_rules) if initial_rules else [],
        }

    async def get_manifest(self) -> dict:
        return dict(self._manifest)

    async def save_manifest(self, manifest: dict) -> None:
        self._manifest = dict(manifest)

    async def list_rules(self) -> list[dict]:
        return list(self._manifest.get("rules", []))

    async def get_rule(self, rule_id: str) -> dict | None:
        return next((r for r in self._manifest.get("rules", []) if r["id"] == rule_id), None)

    async def create_rule(self, rule: dict) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        rule["id"] = f"rule-{uuid4().hex[:6]}"
        rule["created_at"] = now
        rule["updated_at"] = now
        rule.setdefault("enabled", True)
        self._manifest.setdefault("rules", []).append(rule)
        return rule

    async def update_rule(self, rule_id: str, updates: dict) -> dict | None:
        rules = self._manifest.get("rules", [])
        for i, r in enumerate(rules):
            if r["id"] == rule_id:
                updated = {**r, **{k: v for k, v in updates.items() if v is not None}}
                updated["id"] = rule_id
                updated["updated_at"] = datetime.now(timezone.utc).isoformat()
                rules[i] = updated
                return updated
        return None

    async def delete_rule(self, rule_id: str) -> bool:
        rules = self._manifest.get("rules", [])
        before = len(rules)
        self._manifest["rules"] = [r for r in rules if r["id"] != rule_id]
        return len(self._manifest["rules"]) < before


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_engine():
    return MockPolicyEngine()


@pytest.fixture
def mock_repo():
    return InMemoryRuleRepository()


@pytest.fixture
def mock_repo_with_seed():
    """Repository pre-loaded with seed rules."""
    return InMemoryRuleRepository(
        [
            {
                "id": "rule-owner-full",
                "name": "Catalog Owner Full Access",
                "description": "Full permissions",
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
                "created_at": "2026-04-02T00:00:00Z",
                "updated_at": "2026-04-02T00:00:00Z",
            },
            {
                "id": "rule-creator-local",
                "name": "Catalog Creator Local CRUD",
                "description": "Local CRUD only",
                "role": "catalog_creator",
                "permissions": [
                    "catalog:read",
                    "catalog:create",
                    "catalog:update",
                    "catalog:delete",
                ],
                "enabled": True,
                "created_at": "2026-04-02T00:00:00Z",
                "updated_at": "2026-04-02T00:00:00Z",
            },
            {
                "id": "rule-consumer-read",
                "name": "Catalog Consumer Read Only",
                "description": "Read only",
                "role": "catalog_consumer",
                "permissions": ["catalog:read"],
                "enabled": True,
                "created_at": "2026-04-02T00:00:00Z",
                "updated_at": "2026-04-02T00:00:00Z",
            },
        ]
    )


@pytest.fixture
def temp_policies_dir():
    """Temporary directory for policy file I/O tests."""
    with tempfile.TemporaryDirectory() as d:
        yield d


@pytest.fixture
def test_client(mock_engine, mock_repo_with_seed, temp_policies_dir):
    """FastAPI test client with mocked dependencies."""
    from app.core import dependencies
    from app.main import app
    from app.services.rego_generator import PermissionBasedRegoStrategy

    # Override dependency injection
    dependencies.get_policy_engine = lambda: mock_engine
    dependencies.get_rule_repository = lambda: mock_repo_with_seed
    dependencies.get_rego_strategy = lambda: PermissionBasedRegoStrategy()

    # Override services that depend on the above
    dependencies.get_policy_evaluation_service = lambda: __import__(
        "app.services.policy_evaluation", fromlist=["PolicyEvaluationService"]
    ).PolicyEvaluationService(engine=mock_engine)

    dependencies.get_rule_management_service = lambda: __import__(
        "app.services.rule_management", fromlist=["RuleManagementService"]
    ).RuleManagementService(repository=mock_repo_with_seed)

    dependencies.get_policy_deployer_service = lambda: __import__(
        "app.services.policy_deployer", fromlist=["PolicyDeployerService"]
    ).PolicyDeployerService(
        engine=mock_engine,
        repository=mock_repo_with_seed,
        rego_strategy=PermissionBasedRegoStrategy(),
        policies_dir=temp_policies_dir,
    )

    dependencies.get_decision_matrix_service = lambda: __import__(
        "app.services.decision_matrix", fromlist=["DecisionMatrixService"]
    ).DecisionMatrixService(engine=mock_engine, repository=mock_repo_with_seed)

    return TestClient(app)
