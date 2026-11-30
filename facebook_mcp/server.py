"""FastMCP entry point for Mali Creation automated marketing."""
from __future__ import annotations

import json
import hashlib
import marshal
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from . import database as database_module
from . import facebook as facebook_module
from . import service as service_module
from .config import Settings
from .content import generate_content as make_content
from .database import CampaignStore
from .design import generate_advertisement as make_ad
from .service import MarketingService

PUBLISHING_TIMEZONE = ZoneInfo("Asia/Colombo")

mcp = FastMCP("Mali Creation Facebook Marketing")


def _components():
    settings = Settings.load()
    store = CampaignStore(settings.database_path)
    return settings, store, MarketingService(settings, store=store)


@mcp.tool()
def get_server_status() -> dict:
    """Return safe configuration and publishing-gate status; never returns credentials."""
    return _components()[2].status()


@mcp.tool()
def diagnose_publish_reservation(message: str, image_path: str | None = None) -> dict:
    """Read-only runtime, code, database, duplicate-reservation, and daily-slot diagnostic."""
    settings = Settings.load()
    today = datetime.now(PUBLISHING_TIMEZONE).date().isoformat()
    reservation = CampaignStore.diagnose(settings.database_path, message, image_path, today)
    loaded_modules = {
        "facebook_mcp.server": __file__,
        "facebook_mcp.service": service_module.__file__,
        "facebook_mcp.database": database_module.__file__,
        "facebook_mcp.facebook": facebook_module.__file__,
    }
    functions = {
        "server.publish_facebook_post": publish_facebook_post,
        "service.MarketingService.publish": MarketingService.publish,
        "database.CampaignStore.content_hash": CampaignStore.content_hash,
        "database.CampaignStore.is_duplicate": CampaignStore.is_duplicate,
        "database.CampaignStore.claim_publish": CampaignStore.claim_publish,
        "database.CampaignStore._matching_campaigns": CampaignStore._matching_campaigns,
        "database.CampaignStore._matching_reservations": CampaignStore._matching_reservations,
        "database.CampaignStore._daily_slot_reservations": CampaignStore._daily_slot_reservations,
        "facebook.FacebookClient.publish_image": facebook_module.FacebookClient.publish_image,
    }
    fingerprint = hashlib.sha256()
    for name, function in sorted(functions.items()):
        fingerprint.update(name.encode("utf-8"))
        fingerprint.update(marshal.dumps(function.__code__))
    status = {
        "page_configured": bool(settings.page_id),
        "token_configured": bool(settings.access_token),
        "api_version": settings.api_version,
        "publishing_enabled": settings.enable_publishing,
        "dry_run": settings.dry_run,
        "can_publish": settings.can_publish,
    }
    return {
        "server_process_id": os.getpid(),
        "python_executable": sys.executable,
        "loaded_module_paths": loaded_modules,
        "loaded_code_fingerprint": fingerprint.hexdigest(),
        "fingerprinted_functions": sorted(functions),
        "publishing_status": status,
        "database": {key: reservation[key] for key in ("database_path", "database_exists")},
        "advertisement_reservation": {
            "content_hash": reservation.get("content_hash"),
            "reserved_status_filter": list(database_module.RESERVED_STATUSES),
            "matching_campaigns": reservation.get("matching_campaigns", []),
            "reserved": reservation.get("advertisement_reserved"),
            "duplicate_blocking_reason": reservation.get("duplicate_blocking_reason"),
        },
        "daily_slot": {
            "timezone": "Asia/Colombo",
            "date": reservation.get("daily_slot_date", today),
            "taken": reservation.get("daily_slot_taken"),
            "reservations": reservation.get("daily_slot_reservations", []),
        },
    }


@mcp.tool()
def verify_facebook_connection() -> dict:
    """Verify the configured Page and Graph API connectivity."""
    settings, store, service = _components()
    errors = settings.validate(require_credentials=True)
    if errors:
        return {"ok": False, "errors": errors}
    try:
        page = service.client.verify()
        store.log("verify_connection", "success", f"page_id={page.get('id', '')}")
        return {"ok": True, "page": page}
    except Exception as exc:
        store.log("verify_connection", "error", str(exc))
        return {"ok": False, "error": str(exc)}


@mcp.tool()
def validate_facebook_token() -> dict:
    """Validate token metadata without returning the token itself."""
    settings, store, service = _components()
    if settings.validate(require_credentials=True):
        return {"ok": False, "error": "Facebook credentials are not fully configured"}
    try:
        result = service.client.validate_token()
        store.log("validate_token", "success" if result["is_valid"] else "invalid")
        return {"ok": result["is_valid"], **result}
    except Exception as exc:
        store.log("validate_token", "error", str(exc))
        return {"ok": False, "error": str(exc)}


@mcp.tool()
def retrieve_facebook_posts(limit: int = 10) -> dict:
    """Retrieve recent posts from the configured Page."""
    settings, store, service = _components()
    if settings.validate(require_credentials=True):
        return {"ok": False, "error": "Facebook credentials are not fully configured", "posts": []}
    try:
        posts = service.client.posts(limit)
        store.log("retrieve_posts", "success", f"count={len(posts)}")
        return {"ok": True, "posts": posts}
    except Exception as exc:
        store.log("retrieve_posts", "error", str(exc))
        return {"ok": False, "error": str(exc), "posts": []}


@mcp.tool()
def generate_promotional_content(product: str, offer: str, call_to_action: str = "Contact us today", language: str = "both") -> dict:
    """Generate Sinhala, English, or bilingual promotional content."""
    return make_content(product, offer, call_to_action, language)


@mcp.tool()
def generate_advertisement(headline: str, offer: str, filename: str = "advertisement.png", template: str = "modern", product_image: str | None = None) -> dict:
    """Generate a branded professional 1080x1080 PNG using a reusable template."""
    settings, store, _ = _components()
    safe_name = Path(filename).name
    if not safe_name.lower().endswith(".png"):
        safe_name += ".png"
    output = settings.output_dir / safe_name
    result = make_ad(headline, offer, output, settings.brand_path, template, product_image)
    store.record(f"{headline.strip()}\n{offer.strip()}", str(result), "generated")
    store.log("generate_advertisement", "success", f"path={result}")
    return {"ok": True, "path": str(result.resolve()), "width": 1080, "height": 1080, "template": template}


@mcp.tool()
def publish_facebook_post(message: str, image_path: str | None = None) -> dict:
    """Publish text/image content only when both safety gates explicitly allow it; otherwise record a dry run."""
    return _components()[2].publish(message, image_path)


@mcp.tool()
def schedule_facebook_post(message: str, scheduled_for: str, image_path: str | None = None) -> dict:
    """Schedule a post from an ISO-8601 timestamp; dry-run remains enforced by configuration."""
    try:
        when = datetime.fromisoformat(scheduled_for.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("scheduled_for must be ISO-8601") from exc
    if when.tzinfo is None:
        raise ValueError("scheduled_for must include a timezone")
    if when.astimezone(timezone.utc) <= datetime.now(timezone.utc):
        raise ValueError("scheduled_for must be in the future")
    return _components()[2].publish(message, image_path, when)


@mcp.tool()
def daily_activity_report(date: str | None = None, save: bool = True) -> dict:
    """Return and optionally save a JSON daily activity report."""
    settings, store, _ = _components()
    day = date or datetime.now(PUBLISHING_TIMEZONE).date().isoformat()
    datetime.fromisoformat(day)
    report = store.report(day)
    if save:
        report_dir = Path("reports")
        report_dir.mkdir(parents=True, exist_ok=True)
        target = report_dir / f"activity-{day}.json"
        target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        report["saved_to"] = str(target.resolve())
    return report


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
