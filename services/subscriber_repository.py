"""SQLite persistence for optional FloodSense MY email subscriptions."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator


class SubscriberRepositoryError(RuntimeError):
    """Raised when subscriber persistence cannot safely complete."""


class DuplicateActiveSubscriptionError(SubscriberRepositoryError):
    """Raised when an email already has an active subscription for a location."""


SCHEMA = """
CREATE TABLE IF NOT EXISTS subscribers (
    subscriber_id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    location TEXT NOT NULL,
    preferred_time TEXT NOT NULL,
    timezone TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    consent_given INTEGER NOT NULL CHECK (consent_given IN (0, 1)),
    consent_timestamp TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_successful_email_at TEXT,
    last_email_status TEXT,
    unsubscribe_token TEXT NOT NULL UNIQUE,
    UNIQUE (email, location)
);
CREATE INDEX IF NOT EXISTS idx_subscribers_management_token ON subscribers(unsubscribe_token);
CREATE TABLE IF NOT EXISTS email_delivery_log (
    delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
    subscriber_id INTEGER NOT NULL REFERENCES subscribers(subscriber_id),
    scheduled_local_date TEXT NOT NULL,
    attempt_timestamp TEXT NOT NULL,
    delivery_status TEXT NOT NULL,
    provider_message_id TEXT,
    error_category TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (subscriber_id, scheduled_local_date)
);
CREATE INDEX IF NOT EXISTS idx_delivery_log_status ON email_delivery_log(delivery_status, scheduled_local_date);
"""


class SubscriberRepository:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        try:
            connection = sqlite3.connect(self.database_path, timeout=5)
            connection.row_factory = sqlite3.Row
            try:
                yield connection
                connection.commit()
            finally:
                connection.close()
        except sqlite3.Error as exc:
            raise SubscriberRepositoryError("Subscriber database operation failed.") from exc

    def initialise(self) -> None:
        try:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
            with self._connection() as connection:
                connection.executescript(SCHEMA)
        except OSError as exc:
            raise SubscriberRepositoryError("Subscriber database is unavailable.") from exc

    @staticmethod
    def _as_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
        return dict(row) if row is not None else None

    def get_by_email_and_location(self, email: str, location: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM subscribers WHERE email = ? AND location = ?",
                (email, location),
            ).fetchone()
        return self._as_dict(row)

    def get_by_token(self, unsubscribe_token: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM subscribers WHERE unsubscribe_token = ?",
                (unsubscribe_token,),
            ).fetchone()
        return self._as_dict(row)

    def get_active_subscribers(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM subscribers WHERE is_active = 1 AND consent_given = 1 ORDER BY subscriber_id"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_delivery(self, *, subscriber_id: int, scheduled_local_date: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT * FROM email_delivery_log
                WHERE subscriber_id = ? AND scheduled_local_date = ?
                """,
                (subscriber_id, scheduled_local_date),
            ).fetchone()
        return self._as_dict(row)

    def begin_delivery_attempt(
        self,
        *,
        subscriber_id: int,
        scheduled_local_date: str,
        attempted_at: str,
        max_retries: int,
    ) -> dict[str, Any] | None:
        """Claim one daily attempt; a successful record can never be claimed again."""
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                """
                SELECT * FROM email_delivery_log
                WHERE subscriber_id = ? AND scheduled_local_date = ?
                """,
                (subscriber_id, scheduled_local_date),
            ).fetchone()
            if existing is not None:
                if existing["delivery_status"] == "success" or existing["retry_count"] >= max_retries:
                    return None
                retry_count = int(existing["retry_count"]) + 1
                connection.execute(
                    """
                    UPDATE email_delivery_log
                    SET attempt_timestamp = ?, delivery_status = 'sending', error_category = NULL,
                        retry_count = ?, updated_at = ?
                    WHERE delivery_id = ?
                    """,
                    (attempted_at, retry_count, attempted_at, existing["delivery_id"]),
                )
                row = connection.execute(
                    "SELECT * FROM email_delivery_log WHERE delivery_id = ?", (existing["delivery_id"],)
                ).fetchone()
                return dict(row)
            cursor = connection.execute(
                """
                INSERT INTO email_delivery_log (
                    subscriber_id, scheduled_local_date, attempt_timestamp, delivery_status,
                    retry_count, created_at, updated_at
                ) VALUES (?, ?, ?, 'sending', 1, ?, ?)
                """,
                (subscriber_id, scheduled_local_date, attempted_at, attempted_at, attempted_at),
            )
            row = connection.execute("SELECT * FROM email_delivery_log WHERE delivery_id = ?", (cursor.lastrowid,)).fetchone()
            return dict(row)

    def complete_delivery_success(
        self,
        *,
        delivery_id: int,
        provider_message_id: str | None,
        delivered_at: str,
        unsubscribe_token: str,
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE email_delivery_log
                SET delivery_status = 'success', provider_message_id = ?, error_category = NULL, updated_at = ?
                WHERE delivery_id = ?
                """,
                (provider_message_id, delivered_at, delivery_id),
            )
            connection.execute(
                """
                UPDATE subscribers
                SET last_successful_email_at = ?, last_email_status = 'success', updated_at = ?
                WHERE unsubscribe_token = ?
                """,
                (delivered_at, delivered_at, unsubscribe_token),
            )

    def complete_delivery_failure(
        self,
        *,
        delivery_id: int,
        error_category: str,
        failed_at: str,
        unsubscribe_token: str,
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE email_delivery_log
                SET delivery_status = 'failed', error_category = ?, updated_at = ?
                WHERE delivery_id = ?
                """,
                (error_category[:120], failed_at, delivery_id),
            )
            connection.execute(
                """
                UPDATE subscribers
                SET last_email_status = ?, updated_at = ? WHERE unsubscribe_token = ?
                """,
                (error_category[:120], failed_at, unsubscribe_token),
            )

    def add_subscriber(
        self,
        *,
        email: str,
        location: str,
        preferred_time: str,
        timezone: str,
        consent_timestamp: str,
        now: str,
        unsubscribe_token: str,
    ) -> dict[str, Any]:
        try:
            with self._connection() as connection:
                connection.execute(
                    """
                    INSERT INTO subscribers (
                        email, location, preferred_time, timezone, is_active, consent_given,
                        consent_timestamp, created_at, updated_at, unsubscribe_token
                    ) VALUES (?, ?, ?, ?, 1, 1, ?, ?, ?, ?)
                    """,
                    (email, location, preferred_time, timezone, consent_timestamp, now, now, unsubscribe_token),
                )
        except SubscriberRepositoryError as exc:
            if isinstance(exc.__cause__, sqlite3.IntegrityError):
                raise DuplicateActiveSubscriptionError("Subscription already exists.") from exc
            raise
        result = self.get_by_email_and_location(email, location)
        assert result is not None
        return result

    def update_location(self, *, unsubscribe_token: str, location: str, now: str) -> dict[str, Any] | None:
        current = self.get_by_token(unsubscribe_token)
        if current is None:
            return None
        if current["location"] != location:
            duplicate = self.get_by_email_and_location(current["email"], location)
            if duplicate is not None and duplicate["subscriber_id"] != current["subscriber_id"] and duplicate["is_active"]:
                raise DuplicateActiveSubscriptionError("Subscription already exists.")
        with self._connection() as connection:
            connection.execute(
                "UPDATE subscribers SET location = ?, updated_at = ? WHERE unsubscribe_token = ?",
                (location, now, unsubscribe_token),
            )
        return self.get_by_token(unsubscribe_token)

    def update_preferred_time(self, *, unsubscribe_token: str, preferred_time: str, now: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            cursor = connection.execute(
                "UPDATE subscribers SET preferred_time = ?, updated_at = ? WHERE unsubscribe_token = ?",
                (preferred_time, now, unsubscribe_token),
            )
        return self.get_by_token(unsubscribe_token) if cursor.rowcount else None

    def unsubscribe(self, *, unsubscribe_token: str, now: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            cursor = connection.execute(
                "UPDATE subscribers SET is_active = 0, updated_at = ? WHERE unsubscribe_token = ?",
                (now, unsubscribe_token),
            )
        return self.get_by_token(unsubscribe_token) if cursor.rowcount else None

    def reactivate(self, *, unsubscribe_token: str, consent_timestamp: str, now: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            cursor = connection.execute(
                """
                UPDATE subscribers
                SET is_active = 1, consent_given = 1, consent_timestamp = ?, updated_at = ?
                WHERE unsubscribe_token = ?
                """,
                (consent_timestamp, now, unsubscribe_token),
            )
        return self.get_by_token(unsubscribe_token) if cursor.rowcount else None

    def record_delivery_success(self, *, unsubscribe_token: str, delivered_at: str) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE subscribers
                SET last_successful_email_at = ?, last_email_status = 'success', updated_at = ?
                WHERE unsubscribe_token = ?
                """,
                (delivered_at, delivered_at, unsubscribe_token),
            )

    def record_delivery_failure(self, *, unsubscribe_token: str, status: str, now: str) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE subscribers
                SET last_email_status = ?, updated_at = ? WHERE unsubscribe_token = ?
                """,
                (status[:120], now, unsubscribe_token),
            )
