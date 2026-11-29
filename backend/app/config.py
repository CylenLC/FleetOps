from datetime import date, datetime, timezone
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
BUSINESS_ZONE = ZoneInfo("Asia/Shanghai")


def today() -> date:
    return datetime.now(BUSINESS_ZONE).date()


def now() -> datetime:
    # SQLite stores these timestamps as UTC without a timezone suffix.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FLEETOPS_", env_file=ROOT / ".env", extra="ignore"
    )

    environment: Literal["development", "test", "production"] = "development"
    db_path: Path = Path("data/db/fleetops.db")
    upload_path: Path = Path("data/uploads")
    jwt_secret: SecretStr
    token_minutes: int = Field(480, ge=5, le=1440)
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    wechat_app_id: str = ""
    wechat_app_secret: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def validate_settings(self):
        if len(self.jwt_secret.get_secret_value().encode()) < 32:
            raise ValueError("FLEETOPS_JWT_SECRET must contain at least 32 bytes")
        if bool(self.wechat_app_id) != bool(self.wechat_app_secret.get_secret_value()):
            raise ValueError("Configure both WeChat server credentials")
        if self.environment == "production" and any(
            not origin.startswith("https://") or "*" in origin for origin in self.cors_origins
        ):
            raise ValueError("Production CORS origins must be explicit HTTPS origins")
        self.db_path = (ROOT / self.db_path).resolve()
        self.upload_path = (ROOT / self.upload_path).resolve()
        return self
