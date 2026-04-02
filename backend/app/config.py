"""
Application configuration via environment variables.
Uses pydantic-settings for type-safe config with validation.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    opa_base_url: str = "http://opa:8181"
    opa_timeout: float = 3.0
    opa_policy_path: str = "ds/authz/decision"
    policies_dir: str = "/app/policies"
    log_level: str = "INFO"
    app_version: str = "0.1.0"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
