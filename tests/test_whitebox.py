import pytest

from facebook_mcp.database import CampaignStore
from facebook_mcp.service import MarketingService, SafetyError


class ExplodingClient:
    def publish_text(self, *args, **kwargs):
        raise AssertionError("network must not be used in dry-run")


@pytest.mark.whitebox
def test_dry_run_never_calls_api(settings):
    service = MarketingService(settings, client=ExplodingClient())
    result = service.publish("Safe preview")
    assert result["dry_run"] is True
    assert result["message"] == "No Facebook post was created"


@pytest.mark.whitebox
def test_repeated_dry_runs_do_not_reserve_the_post(settings):
    service = MarketingService(settings, client=ExplodingClient())
    first = service.publish("Same campaign")
    second = service.publish(" same   CAMPAIGN ")
    assert first["dry_run"] and second["dry_run"]
    assert not service.store.is_duplicate("Same campaign")


@pytest.mark.whitebox
def test_hash_changes_with_image():
    assert CampaignStore.content_hash("x", "a.png") != CampaignStore.content_hash("x", "b.png")
