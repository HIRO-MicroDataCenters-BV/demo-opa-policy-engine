"""
Unit tests for the policy deployer service.

Tests the deploy cycle: generate Rego -> push to engine -> save files.
Uses mock engine and in-memory repository.
"""

import os

import pytest

from app.services.policy_deployer import PolicyDeployerService
from app.services.rego_generator import PermissionBasedRegoStrategy


@pytest.fixture
def service(mock_engine, mock_repo_with_seed, temp_policies_dir):
    return PolicyDeployerService(
        engine=mock_engine,
        repository=mock_repo_with_seed,
        rego_strategy=PermissionBasedRegoStrategy(),
        policies_dir=temp_policies_dir,
    )


class TestDeploy:
    """Tests for the full deploy cycle."""

    @pytest.mark.asyncio
    async def test_deploy_returns_rego(self, service):
        result = await service.deploy()
        assert "rego" in result
        assert "package ds.authz" in result["rego"]

    @pytest.mark.asyncio
    async def test_deploy_returns_deployed_at(self, service):
        result = await service.deploy()
        assert "deployed_at" in result
        assert result["deployed_at"] is not None

    @pytest.mark.asyncio
    async def test_deploy_returns_rules_count(self, service):
        result = await service.deploy()
        assert result["rules_count"] == 3

    @pytest.mark.asyncio
    async def test_deploy_saves_rego_file(self, service, temp_policies_dir):
        await service.deploy()
        rego_path = os.path.join(temp_policies_dir, "authz.rego")
        assert os.path.exists(rego_path)
        with open(rego_path) as f:
            content = f.read()
        assert "package ds.authz" in content

    @pytest.mark.asyncio
    async def test_deploy_pushes_to_engine(self, service, mock_engine):
        await service.deploy()
        policies = await mock_engine.list_policies()
        assert len(policies) == 1
        assert policies[0]["id"] == "ds_authz"

    @pytest.mark.asyncio
    async def test_deploy_updates_manifest_timestamp(self, service, mock_repo_with_seed):
        await service.deploy()
        manifest = await mock_repo_with_seed.get_manifest()
        assert manifest["last_deployed"] is not None


class TestPreview:
    """Tests for Rego preview (no deployment)."""

    @pytest.mark.asyncio
    async def test_preview_returns_rego(self, service):
        rego = await service.preview()
        assert "package ds.authz" in rego

    @pytest.mark.asyncio
    async def test_preview_does_not_push(self, service, mock_engine):
        await service.preview()
        policies = await mock_engine.list_policies()
        assert len(policies) == 0

    @pytest.mark.asyncio
    async def test_preview_custom_rules(self, service):
        custom = [
            {
                "id": "x",
                "name": "X",
                "role": "catalog_owner",
                "permissions": ["catalog:read"],
                "enabled": True,
            }
        ]
        rego = await service.preview(rules=custom)
        assert 'input.role == "catalog_owner"' in rego


class TestStartupDeploy:
    """Tests for startup deployment."""

    @pytest.mark.asyncio
    async def test_startup_deploy_pushes_policies(self, service, mock_engine):
        result = await service.startup_deploy()
        assert result is True
        policies = await mock_engine.list_policies()
        assert len(policies) == 1

    @pytest.mark.asyncio
    async def test_startup_deploy_empty_rules(self, mock_engine, mock_repo, temp_policies_dir):
        svc = PolicyDeployerService(
            engine=mock_engine,
            repository=mock_repo,
            rego_strategy=PermissionBasedRegoStrategy(),
            policies_dir=temp_policies_dir,
        )
        result = await svc.startup_deploy()
        assert result is True
        policies = await mock_engine.list_policies()
        assert len(policies) == 0
