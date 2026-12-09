"""Local SQLite persistence layer for Doomscroll Monkey."""

from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from doomscroll_monkey.core.models import (
    ActivitySpan,
    AppSettings,
    Category,
    ClassificationRule,
    FocusSession,
    FocusStatus,
)

DEFAULT_RULES: tuple[tuple[str, str, str, Category], ...] = (
    # Process rules
    ("process", "code.exe", "VS Code", Category.WORK),
    ("process", "pycharm64.exe", "PyCharm", Category.WORK),
    ("process", "idea64.exe", "IntelliJ IDEA", Category.WORK),
    ("process", "windowsterminal.exe", "Windows Terminal", Category.WORK),
    ("process", "powershell.exe", "PowerShell", Category.WORK),
    ("process", "winword.exe", "Word", Category.WORK),
    ("process", "excel.exe", "Excel", Category.WORK),
    ("process", "powerpnt.exe", "PowerPoint", Category.WORK),
    ("process", "notion.exe", "Notion", Category.LEARNING),
    ("process", "obsidian.exe", "Obsidian", Category.LEARNING),
    ("process", "anki.exe", "Anki", Category.LEARNING),
    ("process", "figma.exe", "Figma", Category.CREATIVE),
    ("process", "blender.exe", "Blender", Category.CREATIVE),
    ("process", "photoshop.exe", "Photoshop", Category.CREATIVE),
    ("process", "aseprite.exe", "Aseprite", Category.CREATIVE),
    ("process", "spotify.exe", "Spotify", Category.ENTERTAINMENT),
    ("process", "vlc.exe", "VLC", Category.ENTERTAINMENT),
    ("process", "steam.exe", "Steam", Category.ENTERTAINMENT),
    ("process", "discord.exe", "Discord", Category.SOCIAL),
    ("process", "slack.exe", "Slack", Category.WORK),
    ("process", "teams.exe", "Teams", Category.WORK),
    ("process", "telegram.exe", "Telegram", Category.SOCIAL),
    ("process", "whatsapp.exe", "WhatsApp", Category.SOCIAL),
    # Local browser keyword rules (matched in memory only; raw titles never stored)
    ("browser_keyword", "github", "GitHub", Category.WORK),
    ("browser_keyword", "stackoverflow", "Stack Overflow", Category.LEARNING),
    ("browser_keyword", "stack overflow", "Stack Overflow", Category.LEARNING),
    ("browser_keyword", "wikipedia", "Wikipedia", Category.LEARNING),
    ("browser_keyword", "coursera", "Coursera", Category.LEARNING),
    ("browser_keyword", "khan academy", "Khan Academy", Category.LEARNING),
    ("browser_keyword", "mdn", "MDN Docs", Category.LEARNING),
    ("browser_keyword", "google docs", "Google Docs", Category.WORK),
    ("browser_keyword", "figma", "Figma", Category.CREATIVE),
    ("browser_keyword", "youtube", "YouTube", Category.ENTERTAINMENT),
    ("browser_keyword", "netflix", "Netflix", Category.ENTERTAINMENT),
    ("browser_keyword", "twitch", "Twitch", Category.ENTERTAINMENT),
    ("browser_keyword", "reddit", "Reddit", Category.SOCIAL),
    ("browser_keyword", "x.com", "X", Category.SOCIAL),
    ("browser_keyword", "twitter", "X", Category.SOCIAL),
    ("browser_keyword", "instagram", "Instagram", Category.SOCIAL),
)


def default_db_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    folder = base / "DoomscrollMonkey"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "monkey.db"


class Storage:
    """SQLite repository for activity spans, focus sessions, rules, exclusions, and settings."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self._path = Path(db_path) if db_path is not None else default_db_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._rules_cache: list[ClassificationRule] | None = None
        self._excluded_cache: set[str] | None = None
        self._init_schema()
        self._seed_default_rules()

    def close(self) -> None:
        self._conn.close()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS activity_spans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                ended_at TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL,
                app_label TEXT NOT NULL,
                category TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_activity_spans_time
                ON activity_spans(started_at, ended_at);

            CREATE TABLE IF NOT EXISTS focus_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                ended_at TEXT NOT NULL,
                planned_seconds INTEGER NOT NULL,
                actual_seconds INTEGER NOT NULL,
                session_type TEXT NOT NULL,
                status TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_focus_sessions_time
                ON focus_sessions(started_at);

            CREATE TABLE IF NOT EXISTS classification_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                match_type TEXT NOT NULL,
                pattern TEXT NOT NULL,
                label TEXT NOT NULL,
                category TEXT NOT NULL,
                is_default INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS excluded_apps (
                process_name TEXT PRIMARY KEY
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    def _seed_default_rules(self) -> None:
        count = self._conn.execute("SELECT COUNT(*) FROM classification_rules").fetchone()[0]
        if count > 0:
            return
        self._conn.executemany(
            """
            INSERT INTO classification_rules (match_type, pattern, label, category, is_default)
            VALUES (?, ?, ?, ?, 1)
            """,
            [(mt, pat, lbl, cat.value) for mt, pat, lbl, cat in DEFAULT_RULES],
        )
        self._conn.commit()

    def upsert_activity_span(self, span: ActivitySpan) -> int:
        dur = span.duration_seconds
        if span.id is not None:
            self._conn.execute(
                """
                UPDATE activity_spans
                SET started_at = ?, ended_at = ?, duration_seconds = ?, app_label = ?, category = ?
                WHERE id = ?
                """,
                (
                    span.started_at.isoformat(),
                    span.ended_at.isoformat(),
                    dur,
                    span.app_label,
                    span.category.value,
                    span.id,
                ),
            )
            self._conn.commit()
            return span.id

        cur = self._conn.execute(
            """
            INSERT INTO activity_spans (started_at, ended_at, duration_seconds, app_label, category)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                span.started_at.isoformat(),
                span.ended_at.isoformat(),
                dur,
                span.app_label,
                span.category.value,
            ),
        )
        self._conn.commit()
        span.id = int(cur.lastrowid)
        return span.id

    def get_activity_spans(self, start: datetime, end: datetime) -> list[ActivitySpan]:
        rows = self._conn.execute(
            """
            SELECT id, started_at, ended_at, app_label, category
            FROM activity_spans
            WHERE ended_at > ? AND started_at < ?
            ORDER BY started_at ASC
            """,
            (start.isoformat(), end.isoformat()),
        ).fetchall()
        return [
            ActivitySpan(
                id=row["id"],
                started_at=datetime.fromisoformat(row["started_at"]),
                ended_at=datetime.fromisoformat(row["ended_at"]),
                app_label=row["app_label"],
                category=Category(row["category"]),
            )
            for row in rows
        ]

    def get_observed_app_labels(self) -> list[tuple[str, Category]]:
        rows = self._conn.execute(
            """
            SELECT app_label, category, MAX(ended_at) AS last_seen
            FROM activity_spans
            WHERE category != ?
            GROUP BY app_label
            ORDER BY last_seen DESC
            """,
            (Category.IDLE.value,),
        ).fetchall()
        return [(row["app_label"], Category(row["category"])) for row in rows]

    def reclassify_app_label(self, app_label: str, new_category: Category) -> int:
        # Update matching rules for this label, or add a process rule if none exist
        cur_rules = self._conn.execute(
            "UPDATE classification_rules SET category = ? WHERE LOWER(label) = LOWER(?)",
            (new_category.value, app_label),
        )
        if cur_rules.rowcount == 0:
            self._conn.execute(
                """
                INSERT INTO classification_rules (match_type, pattern, label, category, is_default)
                VALUES ('process', ?, ?, ?, 0)
                """,
                (app_label.lower(), app_label, new_category.value),
            )
        cur_spans = self._conn.execute(
            "UPDATE activity_spans SET category = ? WHERE app_label = ?",
            (new_category.value, app_label),
        )
        self._conn.commit()
        self._rules_cache = None
        return cur_spans.rowcount

    def list_rules(self) -> list[ClassificationRule]:
        if self._rules_cache is not None:
            return list(self._rules_cache)
        rows = self._conn.execute(
            """
            SELECT id, match_type, pattern, label, category, is_default
            FROM classification_rules
            ORDER BY is_default ASC, LENGTH(pattern) DESC, label ASC
            """
        ).fetchall()
        self._rules_cache = [
            ClassificationRule(
                id=row["id"],
                match_type=row["match_type"],
                pattern=row["pattern"],
                label=row["label"],
                category=Category(row["category"]),
                is_default=bool(row["is_default"]),
            )
            for row in rows
        ]
        return list(self._rules_cache)

    def add_rule(self, match_type: str, pattern: str, label: str, category: Category) -> int:
        cur = self._conn.execute(
            """
            INSERT INTO classification_rules (match_type, pattern, label, category, is_default)
            VALUES (?, ?, ?, ?, 0)
            """,
            (match_type, pattern.strip().lower(), label.strip(), category.value),
        )
        self._conn.commit()
        self._rules_cache = None
        return int(cur.lastrowid)

    def delete_rule(self, rule_id: int) -> None:
        self._conn.execute("DELETE FROM classification_rules WHERE id = ?", (rule_id,))
        self._conn.commit()
        self._rules_cache = None

    def list_excluded_apps(self) -> set[str]:
        if self._excluded_cache is not None:
            return set(self._excluded_cache)
        rows = self._conn.execute("SELECT process_name FROM excluded_apps").fetchall()
        self._excluded_cache = {row["process_name"] for row in rows}
        return set(self._excluded_cache)

    def resolve_exclusion_aliases(self, name: str) -> set[str]:
        normalized = name.strip().lower()
        aliases = {normalized}
        rows = self._conn.execute(
            """
            SELECT pattern, label FROM classification_rules
            WHERE LOWER(pattern) = ? OR LOWER(label) = ?
            """,
            (normalized, normalized),
        ).fetchall()
        for row in rows:
            aliases.add(row["pattern"].strip().lower())
            aliases.add(row["label"].strip().lower())
        return aliases

    def exclude_app(self, process_name: str, delete_history: bool = False) -> int:
        normalized = process_name.strip().lower()
        aliases = self.resolve_exclusion_aliases(normalized)
        self._conn.execute(
            "INSERT OR IGNORE INTO excluded_apps (process_name) VALUES (?)",
            (normalized,),
        )
        deleted = 0
        if delete_history and aliases:
            placeholders = ",".join("?" for _ in aliases)
            cur = self._conn.execute(
                f"DELETE FROM activity_spans WHERE LOWER(app_label) IN ({placeholders})",
                tuple(aliases),
            )
            deleted = cur.rowcount
        self._conn.commit()
        self._excluded_cache = None
        return deleted

    def unexclude_app(self, process_name: str) -> None:
        self._conn.execute(
            "DELETE FROM excluded_apps WHERE process_name = ?",
            (process_name.strip().lower(),),
        )
        self._conn.commit()
        self._excluded_cache = None

    def record_focus_session(self, session: FocusSession) -> int:
        cur = self._conn.execute(
            """
            INSERT INTO focus_sessions
                (started_at, ended_at, planned_seconds, actual_seconds, session_type, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session.started_at.isoformat(),
                session.ended_at.isoformat(),
                session.planned_seconds,
                session.actual_seconds,
                session.session_type,
                session.status.value,
            ),
        )
        self._conn.commit()
        session.id = int(cur.lastrowid)
        return session.id

    def get_focus_sessions(self, start: datetime, end: datetime) -> list[FocusSession]:
        rows = self._conn.execute(
            """
            SELECT id, started_at, ended_at, planned_seconds, actual_seconds, session_type, status
            FROM focus_sessions
            WHERE started_at >= ? AND started_at < ?
            ORDER BY started_at DESC
            """,
            (start.isoformat(), end.isoformat()),
        ).fetchall()
        return [
            FocusSession(
                id=row["id"],
                started_at=datetime.fromisoformat(row["started_at"]),
                ended_at=datetime.fromisoformat(row["ended_at"]),
                planned_seconds=row["planned_seconds"],
                actual_seconds=row["actual_seconds"],
                session_type=row["session_type"],
                status=FocusStatus(row["status"]),
            )
            for row in rows
        ]

    def load_settings(self) -> AppSettings:
        row = self._conn.execute(
            "SELECT value_json FROM settings WHERE key = 'app_settings'"
        ).fetchone()
        if row is None:
            return AppSettings()
        data = json.loads(row["value_json"])
        defaults = asdict(AppSettings())
        defaults.update({k: v for k, v in data.items() if k in defaults})
        return AppSettings(**defaults)

    def save_settings(self, settings: AppSettings) -> None:
        self._conn.execute(
            """
            INSERT INTO settings (key, value_json)
            VALUES ('app_settings', ?)
            ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json
            """,
            (json.dumps(asdict(settings)),),
        )
        self._conn.commit()

    def clear_activity_history(self) -> None:
        self._conn.execute("DELETE FROM activity_spans")
        self._conn.commit()
