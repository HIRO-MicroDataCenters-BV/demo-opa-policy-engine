"""
Policy deployment service.

Orchestrates: load rules -> generate Rego -> push to engine -> save files.
"""

import logging
import pathlib
from datetime import datetime, timezone

from app.adapters.policy_engine import PolicyEngine
from app.core.exceptions import PolicyDeploymentError
from app.repositories.rule_repository import RuleRepository
from app.services.rego_generator import RegoGenerationStrategy

logger = logging.getLogger("policy_engine.policy_deployer")


class PolicyDeployerService:
    """Generates Rego and deploys to the policy engine."""

    def __init__(
        self,
        engine: PolicyEngine,
        repository: RuleRepository,
        rego_strategy: RegoGenerationStrategy,
        policies_dir: str,
    ):
        self._engine = engine
        self._repo = repository
        self._strategy = rego_strategy
        self._policies_dir = pathlib.Path(policies_dir)

    async def deploy(self) -> dict:
        """Full deploy cycle: generate Rego, push to engine, save to disk."""
        manifest = await self._repo.get_manifest()
        rules = manifest.get("rules", [])

        # Generate Rego using the configured strategy
        rego = self._strategy.generate(rules)

        # Push to engine
        pushed = await self._engine.push_policy("ds_authz", rego)
        if not pushed:
            raise PolicyDeploymentError("Failed to push policy to engine")

        # Save to disk for reference
        try:
            self._policies_dir.mkdir(parents=True, exist_ok=True)
            (self._policies_dir / "authz.rego").write_text(rego, encoding="utf-8")
        except OSError as e:
            logger.warning("Could not save .rego file to disk: %s", e)

        # Update manifest timestamp
        manifest["last_deployed"] = datetime.now(timezone.utc).isoformat()
        await self._repo.save_manifest(manifest)

        logger.info("Policy deployed successfully")
        return {
            "deployed_at": manifest["last_deployed"],
            "rego": rego,
            "rules_count": len([r for r in rules if r.get("enabled", True)]),
        }

    async def preview(self, rules: list[dict] | None = None) -> str:
        """Preview generated Rego without deploying."""
        if rules is None:
            manifest = await self._repo.get_manifest()
            rules = manifest.get("rules", [])
        return self._strategy.generate(rules)

    async def startup_deploy(self) -> bool:
        """Push policies to engine on service startup."""
        manifest = await self._repo.get_manifest()
        rules = manifest.get("rules", [])
        if not rules:
            logger.info("No rules to deploy on startup")
            return True

        rego = self._strategy.generate(rules)
        pushed = await self._engine.push_policy("ds_authz", rego)
        logger.info("Startup deploy: pushed=%s, rules=%d", pushed, len(rules))
        return pushed
