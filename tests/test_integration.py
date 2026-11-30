from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock

import pytest

from facebook_mcp.config import Settings
from facebook_mcp.facebook import FacebookAPIError, FacebookClient, FacebookTransportError
from facebook_mcp.service import MarketingService, SafetyError


class FakeResponse:
    ok = True
    status_code = 200
    def __init__(self, payload): self.payload = payload
    def json(self): return self.payload


@pytest.mark.integration
def test_graph_client_posts_request_is_mocked():
    session = Mock()
    session.request.return_value = FakeResponse({"data": [{"id": "1", "message": "Hi"}]})
    client = FacebookClient("page", "token", session=session)
    assert client.posts(5)[0]["id"] == "1"
    _, url = session.request.call_args.args
    assert url.endswith("/v27.0/page/posts")
    assert session.request.call_args.kwargs["params"]["access_token"] == "token"


@pytest.mark.integration
def test_enabled_publish_uses_mock_only(tmp_path):
    settings = Settings("page", "token", enable_publishing=True, dry_run=False, database_path=tmp_path / "db.sqlite3")
    client = Mock()
    client.publish_text.return_value = {"id": "page_123"}
    result = MarketingService(settings, client=client).publish("Unique live-mode test")
    assert result["facebook"]["id"] == "page_123"
    client.publish_text.assert_called_once_with("Unique live-mode test", None)


@pytest.mark.integration
def test_dry_run_campaign_can_be_published_once(tmp_path):
    db = tmp_path / "db.sqlite3"
    preview_settings = Settings("page", "token", enable_publishing=False, dry_run=True, database_path=db)
    preview = MarketingService(preview_settings).publish("Previously previewed campaign")
    assert preview["dry_run"] is True

    live_settings = Settings("page", "token", enable_publishing=True, dry_run=False, database_path=db)
    client = Mock()
    client.publish_text.return_value = {"id": "page_456"}
    result = MarketingService(live_settings, client=client).publish("Previously previewed campaign")
    assert result["facebook"]["id"] == "page_456"
    client.publish_text.assert_called_once_with("Previously previewed campaign", None)

    from facebook_mcp.database import CampaignStore
    with CampaignStore(db).connect() as con:
        assert [r[0] for r in con.execute("SELECT status FROM campaigns ORDER BY id")] == ["dry_run", "published"]


@pytest.mark.integration
def test_successful_publish_blocks_an_actual_duplicate(tmp_path):
    settings = Settings("page", "token", enable_publishing=True, dry_run=False, database_path=tmp_path / "db.sqlite3")
    client = Mock()
    client.publish_text.return_value = {"id": "page_789"}
    service = MarketingService(settings, client=client)
    service.publish("Once only")
    with pytest.raises(SafetyError, match="Duplicate"):
        service.publish(" once   ONLY ")
    client.publish_text.assert_called_once()


@pytest.mark.integration
def test_explicit_api_failure_is_recorded_and_can_be_retried(tmp_path):
    settings = Settings("page", "token", enable_publishing=True, dry_run=False, database_path=tmp_path / "db.sqlite3")
    client = Mock()
    client.publish_text.side_effect = [FacebookAPIError("rejected"), {"id": "page_retry"}]
    service = MarketingService(settings, client=client)
    with pytest.raises(FacebookAPIError):
        service.publish("Retry after definite failure")
    result = service.publish("Retry after definite failure")
    assert result["facebook"]["id"] == "page_retry"
    from facebook_mcp.database import CampaignStore
    with CampaignStore(settings.database_path).connect() as con:
        assert [r[0] for r in con.execute("SELECT status FROM campaigns ORDER BY id")] == ["failed", "published"]


@pytest.mark.integration
def test_uncertain_transport_result_is_reserved_and_not_retried(tmp_path):
    settings = Settings("page", "token", enable_publishing=True, dry_run=False, database_path=tmp_path / "db.sqlite3")
    client = Mock()
    client.publish_text.side_effect = FacebookTransportError("connection lost")
    service = MarketingService(settings, client=client)
    with pytest.raises(SafetyError, match="uncertain"):
        service.publish("Unknown remote outcome")
    with pytest.raises(SafetyError, match="Duplicate"):
        service.publish("Unknown remote outcome")
    client.publish_text.assert_called_once()


@pytest.mark.integration
def test_enabled_schedule_uses_mock_only(tmp_path):
    settings = Settings("page", "token", enable_publishing=True, dry_run=False, database_path=tmp_path / "db.sqlite3")
    client = Mock()
    client.publish_text.return_value = {"id": "scheduled_1"}
    when = datetime.now(timezone.utc) + timedelta(days=1)
    result = MarketingService(settings, client=client).publish("Tomorrow campaign", scheduled_for=when)
    assert not result["dry_run"]
    client.publish_text.assert_called_once_with("Tomorrow campaign", int(when.timestamp()))


@pytest.mark.integration
def test_api_error_redacts_token():
    session = Mock()
    response = FakeResponse({"error": {"code": 190, "message": "Bad token secret-token"}})
    response.ok = False
    session.request.return_value = response
    with pytest.raises(FacebookAPIError) as exc:
        FacebookClient("page", "secret-token", session=session).verify()
    assert "secret-token" not in str(exc.value)
    assert "[REDACTED]" in str(exc.value)

@pytest.mark.integration
def test_image_post_id_and_verified_permalink(tmp_path):
    settings = Settings('page', 'token', enable_publishing=True, dry_run=False, database_path=tmp_path / 'db.sqlite3')
    image = tmp_path / 'image.png'
    image.write_bytes(b'mocked upload')
    client = Mock()
    client.publish_image.return_value = {'id': 'photo123', 'post_id': 'page_post456'}
    client.post.return_value = {'id': 'page_post456', 'permalink_url': 'https://www.facebook.com/verified/posts/456'}
    service = MarketingService(settings, client=client)
    result = service.publish('Image regression', str(image))
    client.post.assert_called_once_with('page_post456')
    assert result['facebook_post_id'] == 'page_post456'
    with service.store.connect() as con:
        row = con.execute('SELECT * FROM campaigns').fetchone()
        assert row['facebook_post_id'] == 'page_post456'
        assert row['permalink_url'] == result['permalink_url']
    assert service.store.report(datetime.now(timezone.utc).date().isoformat())['campaigns'][0]['permalink_url'] == result['permalink_url']


@pytest.mark.integration
def test_permalink_failure_preserves_publication(tmp_path):
    settings = Settings('page', 'token', enable_publishing=True, dry_run=False, database_path=tmp_path / 'db.sqlite3')
    client = Mock()
    client.publish_text.return_value = {'id': 'page_post'}
    client.post.side_effect = FacebookAPIError('unavailable')
    service = MarketingService(settings, client=client)
    result = service.publish('Keep reservation')
    assert result['ok'] and result['permalink_url'] is None
    with pytest.raises(SafetyError, match='Duplicate'):
        service.publish('Keep reservation')
    client.publish_text.assert_called_once()


@pytest.mark.integration
def test_photo_id_alone_is_not_a_confirmed_post(tmp_path):
    settings = Settings('page', 'token', enable_publishing=True, dry_run=False, database_path=tmp_path / 'db.sqlite3')
    image = tmp_path / 'image.png'
    image.write_bytes(b'mock')
    client = Mock()
    client.publish_image.return_value = {'id': 'photo_only'}
    service = MarketingService(settings, client=client)
    with pytest.raises(SafetyError, match='did not confirm'):
        service.publish('Photo only', str(image))
    assert service.store.is_duplicate('Photo only', str(image))
