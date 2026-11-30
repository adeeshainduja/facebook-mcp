"""SQLite campaign history and publishing safety controls."""
from __future__ import annotations

import hashlib
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator
from zoneinfo import ZoneInfo

PUBLISHING_TIMEZONE = ZoneInfo("Asia/Colombo")
RESERVED_STATUSES = ("published", "scheduled", "publishing", "uncertain")
DAILY_SLOT_STATUSES = ("published", "publishing", "uncertain")


class DuplicateCampaignError(RuntimeError):
    pass


class DailyLimitError(RuntimeError):
    pass


class CampaignStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def _initialize(self) -> None:
        with self.connect() as con:
            con.executescript("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content_hash TEXT NOT NULL,
                    message TEXT NOT NULL,
                    image_path TEXT,
                    status TEXT NOT NULL,
                    facebook_post_id TEXT,
                    scheduled_for TEXT,
                    created_at TEXT NOT NULL,
                    published_at TEXT,
                    error TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_campaign_hash ON campaigns(content_hash);
                CREATE INDEX IF NOT EXISTS idx_campaign_published ON campaigns(published_at);
                CREATE TABLE IF NOT EXISTS activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    details TEXT,
                    created_at TEXT NOT NULL
                );
            """)

    @staticmethod
    def content_hash(message: str, image_path: str | None = None) -> str:
        normalized = " ".join(message.casefold().split())
        return hashlib.sha256(f"{normalized}|{image_path or ''}".encode()).hexdigest()

    def is_duplicate(self, message: str, image_path: str | None = None) -> bool:
        digest = self.content_hash(message, image_path)
        placeholders = ",".join("?" for _ in RESERVED_STATUSES)
        with self.connect() as con:
            return con.execute(
                f"SELECT 1 FROM campaigns WHERE content_hash=? AND status IN ({placeholders}) LIMIT 1",
                (digest, *RESERVED_STATUSES),
            ).fetchone() is not None

    def published_on(self, day: str) -> bool:
        with self.connect() as con:
            return con.execute(
                "SELECT 1 FROM campaigns WHERE status='published' AND substr(published_at,1,10)=? LIMIT 1", (day,)
            ).fetchone() is not None

    @staticmethod
    def _daily_slot_taken(con: sqlite3.Connection, day: str) -> bool:
        placeholders = ",".join("?" for _ in DAILY_SLOT_STATUSES)
        rows = con.execute(
            f"SELECT status,created_at,published_at FROM campaigns WHERE status IN ({placeholders}) AND (status='published' OR scheduled_for IS NULL)",
            DAILY_SLOT_STATUSES,
        ).fetchall()
        for row in rows:
            timestamp = row["published_at"] if row["status"] == "published" and row["published_at"] else row["created_at"]
            instant = datetime.fromisoformat(timestamp)
            if instant.tzinfo is None:
                instant = instant.replace(tzinfo=timezone.utc)
            if instant.astimezone(PUBLISHING_TIMEZONE).date().isoformat() == day:
                return True
        return False

    def claim_publish(self, message: str, image_path: str | None, *, attempt_at: datetime,
                      scheduled_for: str | None = None) -> int:
        """Atomically reserve content and (for immediate posts) today's Colombo slot."""
        if attempt_at.tzinfo is None:
            raise ValueError("attempt_at must include a timezone")
        now_utc = attempt_at.astimezone(timezone.utc)
        day = attempt_at.astimezone(PUBLISHING_TIMEZONE).date().isoformat()
        digest = self.content_hash(message, image_path)
        placeholders = ",".join("?" for _ in RESERVED_STATUSES)
        with self.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            duplicate = con.execute(
                f"SELECT 1 FROM campaigns WHERE content_hash=? AND status IN ({placeholders}) LIMIT 1",
                (digest, *RESERVED_STATUSES),
            ).fetchone()
            if duplicate:
                raise DuplicateCampaignError("Duplicate advertisement blocked")
            if scheduled_for is None and self._daily_slot_taken(con, day):
                raise DailyLimitError("Daily publishing limit reached")
            cur = con.execute(
                "INSERT INTO campaigns(content_hash,message,image_path,status,scheduled_for,created_at) VALUES(?,?,?,?,?,?)",
                (digest, message, image_path, "publishing", scheduled_for, now_utc.isoformat()),
            )
            return int(cur.lastrowid)

    def finish_publish(self, campaign_id: int, status: str, *, post_id: str | None = None,
                       published_at: str | None = None, error: str | None = None) -> None:
        if status not in {"published", "scheduled", "failed", "uncertain"}:
            raise ValueError("invalid final publishing status")
        with self.connect() as con:
            cur = con.execute(
                "UPDATE campaigns SET status=?,facebook_post_id=?,published_at=?,error=? WHERE id=? AND status='publishing'",
                (status, post_id, published_at, error, campaign_id),
            )
            if cur.rowcount != 1:
                raise RuntimeError("Publishing reservation is no longer active")

    def record(self, message: str, image_path: str | None, status: str, *, post_id: str | None = None,
               scheduled_for: str | None = None, error: str | None = None, published_at: str | None = None) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as con:
            cur = con.execute(
                "INSERT INTO campaigns(content_hash,message,image_path,status,facebook_post_id,scheduled_for,created_at,published_at,error) VALUES(?,?,?,?,?,?,?,?,?)",
                (self.content_hash(message, image_path), message, image_path, status, post_id, scheduled_for, now, published_at, error),
            )
            return int(cur.lastrowid)

    def log(self, action: str, outcome: str, details: str = "") -> None:
        with self.connect() as con:
            con.execute("INSERT INTO activity(action,outcome,details,created_at) VALUES(?,?,?,?)",
                        (action, outcome, details[:1000], datetime.now(timezone.utc).isoformat()))

    def report(self, day: str) -> dict:
        with self.connect() as con:
            campaigns = [dict(row) for row in con.execute(
                "SELECT id,status,facebook_post_id,scheduled_for,created_at,published_at,error FROM campaigns WHERE substr(created_at,1,10)=? ORDER BY id", (day,)
            )]
            activities = [dict(row) for row in con.execute(
                "SELECT action,outcome,details,created_at FROM activity WHERE substr(created_at,1,10)=? ORDER BY id", (day,)
            )]
        return {"date": day, "campaign_count": len(campaigns), "campaigns": campaigns,
                "activity_count": len(activities), "activities": activities}
