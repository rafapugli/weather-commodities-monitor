"""
storage.py — SQLite event store for the Weather Commodities Monitor.

Schema:
  events          — canonical scored event records
  raw_captures    — raw ingested content keyed to event (provenance)
  source_health   — last-checked timestamp and status per source
  alert_log       — history of sent alerts (for dedup)
"""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import structlog

log = structlog.get_logger(__name__)

DEFAULT_DB_PATH = Path("data/events.db")


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class EventStore:
    """Thread-safe SQLite-backed event store."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self):
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS events (
                    event_id           TEXT PRIMARY KEY,
                    detected_at        TEXT NOT NULL,
                    updated_at         TEXT NOT NULL,
                    headline           TEXT NOT NULL,
                    summary            TEXT,
                    event_type         TEXT,
                    regions            TEXT,   -- JSON array
                    commodities_affected TEXT, -- JSON array
                    expected_direction TEXT,
                    subscores          TEXT,   -- JSON object
                    composite_relevance REAL,
                    tier               TEXT,
                    rationale          TEXT,
                    status             TEXT DEFAULT 'new',
                    sources            TEXT,   -- JSON array of source objects
                    alerted            INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS raw_captures (
                    capture_id   TEXT PRIMARY KEY,
                    event_id     TEXT,
                    source_name  TEXT,
                    source_url   TEXT,
                    captured_at  TEXT,
                    snippet      TEXT,
                    raw_content  TEXT,
                    FOREIGN KEY (event_id) REFERENCES events(event_id)
                );

                CREATE TABLE IF NOT EXISTS source_health (
                    source_name    TEXT PRIMARY KEY,
                    last_checked   TEXT,
                    last_success   TEXT,
                    status         TEXT DEFAULT 'unknown',
                    error_message  TEXT
                );

                CREATE TABLE IF NOT EXISTS alert_log (
                    alert_id     TEXT PRIMARY KEY,
                    event_id     TEXT,
                    alerted_at   TEXT,
                    channel      TEXT,
                    tier         TEXT,
                    score        REAL
                );

                CREATE INDEX IF NOT EXISTS idx_events_tier
                    ON events (tier, composite_relevance DESC);
                CREATE INDEX IF NOT EXISTS idx_events_status
                    ON events (status);
                CREATE INDEX IF NOT EXISTS idx_events_detected
                    ON events (detected_at DESC);
            """)

    # ---- Events ----

    def upsert_event(self, event: dict) -> str:
        """Insert or update a canonical event record. Returns event_id."""
        event_id = event.get("event_id") or str(uuid.uuid4())
        now = _utcnow()

        def _json(v):
            return json.dumps(v) if isinstance(v, (list, dict)) else v

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT event_id FROM events WHERE event_id = ?", (event_id,)
            ).fetchone()

            if existing:
                conn.execute(
                    """UPDATE events SET
                        updated_at=?, headline=?, summary=?, event_type=?,
                        regions=?, commodities_affected=?, expected_direction=?,
                        subscores=?, composite_relevance=?, tier=?,
                        rationale=?, status=?, sources=?
                       WHERE event_id=?""",
                    (
                        now,
                        event.get("headline"),
                        event.get("summary"),
                        event.get("event_type"),
                        _json(event.get("regions", [])),
                        _json(event.get("commodities_affected", [])),
                        event.get("expected_direction"),
                        _json(event.get("subscores", {})),
                        event.get("composite_relevance"),
                        event.get("tier"),
                        event.get("rationale"),
                        event.get("status", "new"),
                        _json(event.get("sources", [])),
                        event_id,
                    ),
                )
                log.info("event.updated", event_id=event_id, tier=event.get("tier"))
            else:
                conn.execute(
                    """INSERT INTO events
                       (event_id, detected_at, updated_at, headline, summary,
                        event_type, regions, commodities_affected, expected_direction,
                        subscores, composite_relevance, tier, rationale, status, sources, alerted)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0)""",
                    (
                        event_id,
                        event.get("detected_at", now),
                        now,
                        event.get("headline"),
                        event.get("summary"),
                        event.get("event_type"),
                        _json(event.get("regions", [])),
                        _json(event.get("commodities_affected", [])),
                        event.get("expected_direction"),
                        _json(event.get("subscores", {})),
                        event.get("composite_relevance"),
                        event.get("tier"),
                        event.get("rationale"),
                        event.get("status", "new"),
                        _json(event.get("sources", [])),
                    ),
                )
                log.info("event.created", event_id=event_id, tier=event.get("tier"))

        return event_id

    def mark_alerted(self, event_id: str, channel: str, tier: str, score: float):
        now = _utcnow()
        with self._connect() as conn:
            conn.execute(
                "UPDATE events SET alerted=1, updated_at=? WHERE event_id=?",
                (now, event_id),
            )
            conn.execute(
                "INSERT INTO alert_log (alert_id, event_id, alerted_at, channel, tier, score) VALUES (?,?,?,?,?,?)",
                (str(uuid.uuid4()), event_id, now, channel, tier, score),
            )

    def get_event(self, event_id: str) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM events WHERE event_id=?", (event_id,)
            ).fetchone()
        if row:
            return _row_to_event(dict(row))
        return None

    def get_recent_events(self, limit: int = 50, min_tier: str = "Low") -> list[dict]:
        tier_order = {"Critical": 1, "High": 2, "Medium": 3, "Low": 4, "Noise": 5}
        min_order = tier_order.get(min_tier, 4)
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT * FROM events
                   WHERE tier IN ({})
                   ORDER BY composite_relevance DESC, detected_at DESC
                   LIMIT ?""".format(
                    ",".join(
                        f"'{t}'"
                        for t, o in tier_order.items()
                        if o <= min_order
                    )
                ),
                (limit,),
            ).fetchall()
        return [_row_to_event(dict(r)) for r in rows]

    def get_unalerted_events(self, min_tier: str = "High") -> list[dict]:
        tier_values = {
            "Critical": ["Critical"],
            "High": ["Critical", "High"],
            "Medium": ["Critical", "High", "Medium"],
        }.get(min_tier, ["Critical", "High"])
        placeholders = ",".join("?" * len(tier_values))
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM events WHERE alerted=0 AND tier IN ({placeholders}) ORDER BY composite_relevance DESC",
                tier_values,
            ).fetchall()
        return [_row_to_event(dict(r)) for r in rows]

    def search_events(
        self,
        commodity: Optional[str] = None,
        region: Optional[str] = None,
        tier: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict]:
        clauses = []
        params = []
        if commodity:
            clauses.append("commodities_affected LIKE ?")
            params.append(f"%{commodity}%")
        if region:
            clauses.append("regions LIKE ?")
            params.append(f"%{region}%")
        if tier:
            clauses.append("tier = ?")
            params.append(tier)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM events {where} ORDER BY detected_at DESC LIMIT ?",
                params,
            ).fetchall()
        return [_row_to_event(dict(r)) for r in rows]

    # ---- Raw captures ----

    def save_raw_capture(
        self,
        event_id: str,
        source_name: str,
        source_url: str,
        snippet: str,
        raw_content: str = "",
    ):
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO raw_captures
                   (capture_id, event_id, source_name, source_url, captured_at, snippet, raw_content)
                   VALUES (?,?,?,?,?,?,?)""",
                (
                    str(uuid.uuid4()),
                    event_id,
                    source_name,
                    source_url,
                    _utcnow(),
                    snippet[:2000],
                    raw_content[:10000],
                ),
            )

    # ---- Source health ----

    def update_source_health(self, source_name: str, status: str, error: str = ""):
        now = _utcnow()
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO source_health (source_name, last_checked, last_success, status, error_message)
                   VALUES (?,?,?,?,?)
                   ON CONFLICT(source_name) DO UPDATE SET
                     last_checked=excluded.last_checked,
                     last_success=CASE WHEN excluded.status='ok' THEN excluded.last_checked ELSE last_success END,
                     status=excluded.status,
                     error_message=excluded.error_message""",
                (source_name, now, now if status == "ok" else None, status, error),
            )

    def get_source_health(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM source_health ORDER BY source_name").fetchall()
        return [dict(r) for r in rows]


def _row_to_event(row: dict) -> dict:
    """Deserialize JSON fields in a raw database row."""
    for field in ("regions", "commodities_affected", "subscores", "sources"):
        if isinstance(row.get(field), str):
            try:
                row[field] = json.loads(row[field])
            except (json.JSONDecodeError, TypeError):
                row[field] = [] if field != "subscores" else {}
    row["alerted"] = bool(row.get("alerted"))
    return row
