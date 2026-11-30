"""Configuration that never logs credential values."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    page_id: str
    access_token: str
    api_version: str = "v27.0"
    enable_publishing: bool = False
    dry_run: bool = True
    database_path: Path = Path("data/campaigns.sqlite3")
    output_dir: Path = Path("generated_ads")
    brand_path: Path = Path("brand.md")

    @classmethod
    def load(cls, env_path: str | Path = ".env") -> "Settings":
        load_dotenv(dotenv_path=env_path, override=False)
        return cls(
            page_id=os.getenv("FACEBOOK_PAGE_ID", "").strip(),
            access_token=os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip(),
            api_version=os.getenv("FACEBOOK_API_VERSION", "v27.0").strip() or "v27.0",
            enable_publishing=_bool("ENABLE_PUBLISHING", False),
            dry_run=_bool("DRY_RUN", True),
            database_path=Path(os.getenv("DATABASE_PATH", "data/campaigns.sqlite3")),
            output_dir=Path(os.getenv("OUTPUT_DIR", "generated_ads")),
            brand_path=Path(os.getenv("BRAND_PATH", "brand.md")),
        )

    @property
    def can_publish(self) -> bool:
        return self.enable_publishing and not self.dry_run

    def validate(self, require_credentials: bool = False) -> list[str]:
        errors: list[str] = []
        if require_credentials and not self.page_id:
            errors.append("FACEBOOK_PAGE_ID is not configured")
        if require_credentials and not self.access_token:
            errors.append("FACEBOOK_PAGE_ACCESS_TOKEN is not configured")
        if self.api_version != "v27.0":
            errors.append("FACEBOOK_API_VERSION must be v27.0")
        return errors
