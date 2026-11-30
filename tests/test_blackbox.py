import pytest

from facebook_mcp.config import Settings
from facebook_mcp.service import MarketingService


@pytest.mark.blackbox
def test_public_status_has_no_secret(settings):
    status = MarketingService(settings).status()
    assert status["token_configured"] is True
    assert "secret-token" not in repr(status)
    assert status["can_publish"] is False


@pytest.mark.blackbox
def test_missing_image_rejected(settings):
    with pytest.raises(ValueError, match="does not exist"):
        MarketingService(settings).publish("Image post", "missing.png")


@pytest.mark.blackbox
def test_empty_message_rejected(settings):
    with pytest.raises(ValueError, match="required"):
        MarketingService(settings).publish("  ")
