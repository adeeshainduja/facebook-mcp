"""Business rules joining API, design, content, and campaign history."""
from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

from .config import Settings
from .database import CampaignStore, DailyLimitError, DuplicateCampaignError
from .facebook import FacebookAPIError, FacebookClient, FacebookTransportError

PUBLISHING_TIMEZONE = ZoneInfo("Asia/Colombo")


class SafetyError(RuntimeError):
    pass


class MarketingService:
    def __init__(self, settings: Settings, store: CampaignStore | None = None, client: FacebookClient | None = None):
        self.settings = settings
        self.store = store or CampaignStore(settings.database_path)
        self.client = client or FacebookClient(settings.page_id, settings.access_token, settings.api_version)

    def status(self) -> dict:
        return {"page_configured": bool(self.settings.page_id), "token_configured": bool(self.settings.access_token),
                "api_version": self.settings.api_version, "dry_run": self.settings.dry_run,
                "publishing_enabled": self.settings.enable_publishing, "can_publish": self.settings.can_publish}

    def _validate(self) -> None:
        errors = self.settings.validate(require_credentials=self.settings.can_publish)
        if errors:
            raise SafetyError("; ".join(errors))

    def publish(self, message: str, image_path: str | None = None, scheduled_for: datetime | None = None) -> dict:
        message = message.strip()
        if not message:
            raise ValueError("message is required")
        if image_path and not Path(image_path).is_file():
            raise ValueError("image_path does not exist")
        self._validate()
        schedule_iso = scheduled_for.astimezone(timezone.utc).isoformat() if scheduled_for else None
        if not self.settings.can_publish:
            if self.store.is_duplicate(message, image_path):
                raise SafetyError("Duplicate advertisement blocked")
            campaign_id = self.store.record(message, image_path, "dry_run", scheduled_for=schedule_iso)
            self.store.log("schedule" if scheduled_for else "publish", "dry_run", f"campaign_id={campaign_id}")
            return {"ok": True, "dry_run": True, "campaign_id": campaign_id, "scheduled_for": schedule_iso,
                    "message": "No Facebook post was created"}
        try:
            campaign_id = self.store.claim_publish(
                message, image_path, attempt_at=datetime.now(PUBLISHING_TIMEZONE), scheduled_for=schedule_iso
            )
        except (DuplicateCampaignError, DailyLimitError) as exc:
            raise SafetyError(str(exc)) from exc
        timestamp = int(scheduled_for.timestamp()) if scheduled_for else None
        try:
            result = self.client.publish_image(message, image_path, timestamp) if image_path else self.client.publish_text(message, timestamp)
        except FacebookTransportError:
            self.store.finish_publish(campaign_id, "uncertain", error="Request outcome could not be confirmed")
            self.store.log("schedule" if scheduled_for else "publish", "uncertain", f"campaign_id={campaign_id}")
            raise SafetyError("Facebook request outcome is uncertain; verify the Page before retrying") from None
        except FacebookAPIError:
            self.store.finish_publish(campaign_id, "failed", error="Facebook rejected the request")
            self.store.log("schedule" if scheduled_for else "publish", "failed", f"campaign_id={campaign_id}")
            raise
        except Exception:
            self.store.finish_publish(campaign_id, "uncertain", error="Request outcome could not be confirmed")
            self.store.log("schedule" if scheduled_for else "publish", "uncertain", f"campaign_id={campaign_id}")
            raise SafetyError("Facebook request outcome is uncertain; verify the Page before retrying") from None
        post_id = (result.get("post_id") or (result.get("id") if not image_path else None)) if isinstance(result, dict) else None
        if not post_id:
            self.store.finish_publish(campaign_id, "uncertain", error="Facebook response did not include a post ID")
            self.store.log("schedule" if scheduled_for else "publish", "uncertain", f"campaign_id={campaign_id}")
            raise SafetyError("Facebook response did not confirm a post ID; verify the Page before retrying")
        status = "scheduled" if scheduled_for else "published"
        published_at = None if scheduled_for else datetime.now(PUBLISHING_TIMEZONE).isoformat()
        self.store.finish_publish(campaign_id, status, post_id=post_id, published_at=published_at)
        self.store.log("schedule" if scheduled_for else "publish", "success", f"campaign_id={campaign_id}")
        permalink = None
        # Publication is already recorded: a metadata lookup failure must never trigger a retry.
        try:
            metadata = self.client.post(post_id)
            if isinstance(metadata, dict) and metadata.get("id") == post_id:
                value = metadata.get("permalink_url")
                if isinstance(value, str) and value:
                    permalink = value
                    self.store.save_permalink(campaign_id, permalink)
        except Exception:
            self.store.log("permalink_lookup", "unavailable", f"campaign_id={campaign_id}")
        return {"ok": True, "dry_run": False, "campaign_id": campaign_id, "facebook": result,
                "facebook_post_id": post_id, "permalink_url": permalink}
