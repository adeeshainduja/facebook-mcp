"""Minimal Facebook Graph API v27.0 client."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import requests


class FacebookAPIError(RuntimeError):
    pass


class FacebookTransportError(FacebookAPIError):
    """The request may have reached Facebook, but no conclusive response arrived."""
    pass


class FacebookClient:
    def __init__(self, page_id: str, access_token: str, api_version: str = "v27.0", session=None):
        self.page_id = page_id
        self.access_token = access_token
        self.api_version = api_version
        self.base_url = f"https://graph.facebook.com/{api_version}"
        self.session = session or requests.Session()

    def _safe(self, message: object) -> str:
        text = str(message)
        return text.replace(self.access_token, "[REDACTED]") if self.access_token else text

    def _request(self, method: str, endpoint: str, **kwargs) -> dict[str, Any]:
        params = dict(kwargs.pop("params", {}))
        params["access_token"] = self.access_token
        try:
            response = self.session.request(method, f"{self.base_url}/{endpoint.lstrip('/')}", params=params, timeout=30, **kwargs)
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise FacebookTransportError(f"Facebook API transport failed: {type(exc).__name__}") from exc
        if not response.ok or "error" in payload:
            error = payload.get("error", {})
            message = self._safe(error.get("message", "Unknown error"))
            raise FacebookAPIError(f"Facebook API error {error.get('code', response.status_code)}: {message}")
        return payload

    def verify(self) -> dict:
        return self._request("GET", self.page_id, params={"fields": "id,name"})

    def validate_token(self) -> dict:
        result = self._request("GET", "debug_token", params={"input_token": self.access_token})
        data = result.get("data", {})
        return {"is_valid": bool(data.get("is_valid")), "expires_at": data.get("expires_at"),
                "scopes": data.get("scopes", [])}

    def posts(self, limit: int = 10) -> list[dict]:
        data = self._request("GET", f"{self.page_id}/posts", params={"fields": "id,message,created_time,permalink_url", "limit": min(max(limit, 1), 100)})
        return data.get("data", [])

    def post(self, post_id: str) -> dict:
        return self._request("GET", post_id, params={
            "fields": "id,permalink_url,is_published,is_hidden,created_time"})

    def publish_text(self, message: str, scheduled_timestamp: int | None = None) -> dict:
        data: dict[str, Any] = {"message": message}
        if scheduled_timestamp:
            data.update({"published": "false", "scheduled_publish_time": str(scheduled_timestamp)})
        return self._request("POST", f"{self.page_id}/feed", data=data)

    def publish_image(self, message: str, image_path: str, scheduled_timestamp: int | None = None) -> dict:
        data: dict[str, Any] = {"caption": message}
        if scheduled_timestamp:
            data.update({"published": "false", "scheduled_publish_time": str(scheduled_timestamp)})
        with Path(image_path).open("rb") as image:
            return self._request("POST", f"{self.page_id}/photos", data=data, files={"source": image})
