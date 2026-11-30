from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from zoneinfo import ZoneInfo

import pytest
from PIL import Image

from facebook_mcp.content import generate_content
from facebook_mcp.database import CampaignStore, DailyLimitError, DuplicateCampaignError
from facebook_mcp.design import generate_advertisement, load_brand


def test_bilingual_content():
    result = generate_content("Gift Box", "20% off")
    assert "Gift Box" in result["english"]
    assert "අදම" in result["sinhala"]
    assert result["combined"].count("#MaliCreation") == 2


def test_invalid_language():
    with pytest.raises(ValueError):
        generate_content("Product", "Offer", language="French")


def test_store_duplicate_and_daily_limit(tmp_path):
    store = CampaignStore(tmp_path / "db.sqlite3")
    assert not store.is_duplicate(" Hello   World ")
    store.record("hello world", None, "published", published_at="2026-11-30T01:00:00+00:00")
    assert store.is_duplicate("HELLO WORLD")
    assert store.published_on("2026-11-30")


@pytest.mark.parametrize("status", ["generated", "dry_run", "failed"])
def test_non_reserved_history_states_do_not_block_publish(tmp_path, status):
    store = CampaignStore(tmp_path / f"{status}.sqlite3")
    store.record("Retryable campaign", None, status)
    assert not store.is_duplicate("Retryable campaign")


@pytest.mark.parametrize("status", ["published", "scheduled", "publishing", "uncertain"])
def test_reserved_history_states_block_duplicate_publish(tmp_path, status):
    store = CampaignStore(tmp_path / f"{status}.sqlite3")
    store.record("Reserved campaign", None, status)
    assert store.is_duplicate("Reserved campaign")


@pytest.mark.parametrize("same_content,expected_error", [
    (True, DuplicateCampaignError),
    (False, DailyLimitError),
])
def test_concurrent_claims_reserve_content_and_colombo_day(tmp_path, same_content, expected_error):
    db = tmp_path / "concurrent.sqlite3"
    stores = [CampaignStore(db), CampaignStore(db)]
    barrier = Barrier(2)
    attempt_at = datetime(2026, 11, 30, 12, 0, tzinfo=ZoneInfo("Asia/Colombo"))

    def claim(index):
        barrier.wait()
        message = "Same payload" if same_content or index == 0 else "Different payload"
        try:
            return stores[index].claim_publish(message, None, attempt_at=attempt_at)
        except expected_error:
            return expected_error.__name__

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(claim, range(2)))
    assert sum(isinstance(outcome, int) for outcome in outcomes) == 1
    assert outcomes.count(expected_error.__name__) == 1


def test_colombo_day_is_used_for_daily_publish_guard(tmp_path, monkeypatch):
    from facebook_mcp import service as service_module
    from facebook_mcp.config import Settings
    from facebook_mcp.service import MarketingService, SafetyError

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 30, 1, 0, tzinfo=ZoneInfo("UTC")).astimezone(tz)

    monkeypatch.setattr(service_module, "datetime", FrozenDateTime)
    settings = Settings("page", "token", enable_publishing=True, dry_run=False,
                        database_path=tmp_path / "db.sqlite3")
    store = CampaignStore(settings.database_path)
    store.record("Earlier Colombo post", None, "published", published_at="2026-11-30T00:30:00+05:30")
    with pytest.raises(SafetyError, match="Daily publishing limit"):
        MarketingService(settings, store=store, client=object()).publish("Another post")


def test_default_report_date_uses_colombo_timezone(monkeypatch, tmp_path):
    from facebook_mcp import server as server_module
    from datetime import datetime
    from zoneinfo import ZoneInfo

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 29, 20, 0, tzinfo=ZoneInfo("UTC")).astimezone(tz)

    monkeypatch.setattr(server_module, "datetime", FrozenDateTime)
    monkeypatch.setattr(server_module, "_components", lambda: (type("S", (), {"output_dir": tmp_path})(), CampaignStore(tmp_path / "db.sqlite3"), None))
    report = server_module.daily_activity_report(save=False)
    assert report["date"] == "2026-11-30"


@pytest.mark.parametrize("template", ["modern", "minimal", "bold"])
def test_ad_templates_are_square(tmp_path, template):
    target = tmp_path / f"{template}.png"
    generate_advertisement("A Beautiful Gift", "Save 20% today", target, Path("brand.md"), template)
    with Image.open(target) as image:
        assert image.size == (1080, 1080)
        assert image.format == "PNG"


def test_brand_parser():
    brand = load_brand(Path("brand.md"))
    assert brand["business_name"] == "Mali Creation"
