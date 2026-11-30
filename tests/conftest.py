from pathlib import Path

import pytest

from facebook_mcp.config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(page_id="page-1", access_token="secret-token", enable_publishing=False, dry_run=True,
                    database_path=tmp_path / "test.sqlite3", output_dir=tmp_path / "ads",
                    brand_path=Path("brand.md"))
