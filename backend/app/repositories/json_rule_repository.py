"""
JSON-file-based rule repository.

Stores rules in a JSON manifest file on disk.
Can be swapped for a database-backed repository later.
"""

import json
import logging
import pathlib
from datetime import datetime, timezone
from uuid import uuid4

logger = logging.getLogger("policy_engine.json_rule_repository")


class JsonRuleRepository:
    """Concrete RuleRepository backed by a JSON file."""

    def __init__(self, policies_dir: str):
        self._dir = pathlib.Path(policies_dir)
        self._manifest_path = self._dir / "seed_rules.json"

    async def get_manifest(self) -> dict:
        """Load manifest from disk."""
        if self._manifest_path.exists():
            return json.loads(self._manifest_path.read_text(encoding="utf-8"))
        return {"version": 1, "last_deployed": None, "rules": []}

    async def save_manifest(self, manifest: dict) -> None:
        """Write manifest to disk."""
        self._dir.mkdir(parents=True, exist_ok=True)
        self._manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )

    async def list_rules(self) -> list[dict]:
        """Return all rules."""
        manifest = await self.get_manifest()
        return manifest.get("rules", [])

    async def get_rule(self, rule_id: str) -> dict | None:
        """Find a rule by ID."""
        rules = await self.list_rules()
        return next((r for r in rules if r["id"] == rule_id), None)

    async def create_rule(self, rule: dict) -> dict:
        """Add a new rule with generated ID and timestamps."""
        manifest = await self.get_manifest()
        now = datetime.now(timezone.utc).isoformat()
        rule["id"] = f"rule-{uuid4().hex[:6]}"
        rule["created_at"] = now
        rule["updated_at"] = now
        rule.setdefault("enabled", True)
        manifest.setdefault("rules", []).append(rule)
        await self.save_manifest(manifest)
        return rule

    async def update_rule(self, rule_id: str, updates: dict) -> dict | None:
        """Update fields on an existing rule."""
        manifest = await self.get_manifest()
        rules = manifest.get("rules", [])
        for i, r in enumerate(rules):
            if r["id"] == rule_id:
                # Merge updates, preserve id and created_at
                updated = {**r, **{k: v for k, v in updates.items() if v is not None}}
                updated["id"] = rule_id
                updated["created_at"] = r.get("created_at", datetime.now(timezone.utc).isoformat())
                updated["updated_at"] = datetime.now(timezone.utc).isoformat()
                rules[i] = updated
                await self.save_manifest(manifest)
                return updated
        return None

    async def delete_rule(self, rule_id: str) -> bool:
        """Remove a rule by ID."""
        manifest = await self.get_manifest()
        rules = manifest.get("rules", [])
        before = len(rules)
        manifest["rules"] = [r for r in rules if r["id"] != rule_id]
        if len(manifest["rules"]) < before:
            await self.save_manifest(manifest)
            return True
        return False
