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
            columns = {row[1] for row in con.execute("PRAGMA table_info(campaigns)")}
            if "permalink_url" not in columns:
                con.execute("ALTER TABLE campaigns ADD COLUMN permalink_url TEXT")

    def save_permalink(self, campaign_id: int, permalink_url: str) -> None:
        with self.connect() as con:
            con.execute("UPDATE campaigns SET permalink_url=? WHERE id=?",
                        (permalink_url, campaign_id))

    @staticmethod
    def content_hash(message: str, image_path: str | None = None) -> str:
        normalized = " ".join(message.casefold().split())
        return hashlib.sha256(f"{normalized}|{image_path or ''}".encode()).hexdigest()

    def is_duplicate(self, message: str, image_path: str | None = None) -> bool:
        digest = self.content_hash(message, image_path)
        with self.connect() as con:
            return bool(self._matching_reservations(con, digest))

    @staticmethod
    def _matching_campaigns(con: sqlite3.Connection, digest: str) -> list[sqlite3.Row]:
        return con.execute(
            "SELECT id,status,scheduled_for,published_at,created_at FROM campaigns WHERE content_hash=? ORDER BY id",
            (digest,),
        ).fetchall()

    @classmethod
    def _matching_reservations(cls, con: sqlite3.Connection, digest: str) -> list[sqlite3.Row]:
        return [row for row in cls._matching_campaigns(con, digest) if row["status"] in RESERVED_STATUSES]

    def published_on(self, day: str) -> bool:
        with self.connect() as con:
            return con.execute(
                "SELECT 1 FROM campaigns WHERE status='published' AND substr(published_at,1,10)=? LIMIT 1", (day,)
            ).fetchone() is not None

    @staticmethod
    def _daily_slot_reservations(con: sqlite3.Connection, day: str) -> list[sqlite3.Row]:
        placeholders = ",".join("?" for _ in DAILY_SLOT_STATUSES)
        rows = con.execute(
            f"SELECT id,status,scheduled_for,created_at,published_at FROM campaigns "
            f"WHERE status IN ({placeholders}) AND (status='published' OR scheduled_for IS NULL)",
            DAILY_SLOT_STATUSES,
        ).fetchall()
        reservations = []
        for row in rows:
            timestamp = row["published_at"] if row["status"] == "published" and row["published_at"] else row["created_at"]
            instant = datetime.fromisoformat(timestamp)
            if instant.tzinfo is None:
                instant = instant.replace(tzinfo=timezone.utc)
            if instant.astimezone(PUBLISHING_TIMEZONE).date().isoformat() == day:
                reservations.append(row)
        return reservations

    @classmethod
    def diagnose(cls, path: Path | str, message: str, image_path: str | None, day: str) -> dict:
        """Read-only reservation and daily-slot diagnostic; does not initialize or alter the database."""
        db_path = Path(path).resolve()
        if not db_path.is_file():
            return {"database_path": str(db_path), "database_exists": False,
                    "reservation_status": "unavailable", "daily_slot": "unavailable",
                    "duplicate_blocking_reason": "campaign database does not exist"}
        uri = db_path.as_uri() + "?mode=ro"
        digest = cls.content_hash(message, image_path)
        con = sqlite3.connect(uri, uri=True)
        try:
            con.row_factory = sqlite3.Row
            campaigns = cls._matching_campaigns(con, digest)
            matches = [row for row in campaigns if row["status"] in RESERVED_STATUSES]
            daily = cls._daily_slot_reservations(con, day)
        finally:
            con.close()
        match_states = [{"campaign_id": row["id"], "status": row["status"],
                         "reserved": row["status"] in RESERVED_STATUSES,
                         "scheduled": row["scheduled_for"] is not None,
                         "published": row["published_at"] is not None}
                        for row in campaigns]
        reserved = bool(matches)
        if reserved:
            blocker = "matching campaign is reserved: " + ", ".join(
                f"id={row['campaign_id']} status={row['status']}" for row in match_states
            )
        else:
            blocker = None
        daily_states = [{"campaign_id": row["id"], "status": row["status"]} for row in daily]
        return {
            "database_path": str(db_path), "database_exists": True,
            "content_hash": digest,
            "matching_campaigns": match_states,
            "advertisement_reserved": reserved,
            "duplicate_blocking_reason": blocker,
            "daily_slot_date": day,
            "daily_slot_taken": bool(daily_states),
            "daily_slot_reservations": daily_states,
        }

    @staticmethod
    def _daily_slot_taken(con: sqlite3.Connection, day: str) -> bool:
        return bool(CampaignStore._daily_slot_reservations(con, day))

    def claim_publish(self, message: str, image_path: str | None, *, attempt_at: datetime,
                      scheduled_for: str | None = None) -> int:
        """Atomically reserve content and (for immediate posts) today's Colombo slot."""
        if attempt_at.tzinfo is None:
            raise ValueError("attempt_at must include a timezone")
        now_utc = attempt_at.astimezone(timezone.utc)
        day = attempt_at.astimezone(PUBLISHING_TIMEZONE).date().isoformat()
        digest = self.content_hash(message, image_path)
        with self.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            if self._matching_reservations(con, digest):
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
                "SELECT id,status,facebook_post_id,permalink_url,scheduled_for,created_at,published_at,error FROM campaigns WHERE substr(created_at,1,10)=? ORDER BY id", (day,)
            )]
            activities = [dict(row) for row in con.execute(
                "SELECT action,outcome,details,created_at FROM activity WHERE substr(created_at,1,10)=? ORDER BY id", (day,)
            )]
        return {"date": day, "campaign_count": len(campaigns), "campaigns": campaigns,
                "activity_count": len(activities), "activities": activities}
