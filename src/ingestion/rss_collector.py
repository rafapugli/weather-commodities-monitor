"""
rss_collector.py — Ingest RSS/Atom feeds from configured sources.

Returns a list of raw content dicts ready for extraction.
"""

import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import feedparser
import structlog

log = structlog.get_logger(__name__)

# Simple in-memory seen-items cache (persists for the process lifetime)
_seen_guids: set[str] = set()


def _guid(entry: Any) -> str:
    """Stable identifier for an RSS entry."""
    raw = getattr(entry, "id", None) or getattr(entry, "link", "") or getattr(entry, "title", "")
    return hashlib.sha256(raw.encode()).hexdigest()


def collect_rss(source: dict, max_items: int = 20, seen_cache: set | None = None) -> list[dict]:
    """
    Fetch and parse an RSS feed from a source config entry.

    Returns a list of raw content dicts:
    {
        "source_name": str,
        "source_url": str,
        "title": str,
        "content": str,        # headline + summary + full content
        "url": str,            # item permalink
        "captured_at": str,    # ISO-8601
    }
    """
    if seen_cache is None:
        seen_cache = _seen_guids

    url = source.get("url", "")
    name = source.get("name", url)

    try:
        feed = feedparser.parse(url, agent="WeatherCommoditiesMonitor/1.0 (+contact:rafapugli@gmail.com)")
    except Exception as exc:
        log.error("rss.fetch_failed", source=name, url=url, error=str(exc))
        return []

    if feed.bozo and not feed.entries:
        log.warning("rss.parse_error", source=name, url=url)
        return []

    items = []
    for entry in feed.entries[:max_items]:
        guid = _guid(entry)
        if guid in seen_cache:
            continue
        seen_cache.add(guid)

        title = getattr(entry, "title", "")
        summary = getattr(entry, "summary", "") or getattr(entry, "description", "")
        content_blocks = getattr(entry, "content", [])
        full_content = " ".join(c.get("value", "") for c in content_blocks) if content_blocks else ""
        link = getattr(entry, "link", url)

        # Published date
        published_parsed = getattr(entry, "published_parsed", None)
        if published_parsed:
            captured_at = datetime(*published_parsed[:6], tzinfo=timezone.utc).isoformat()
        else:
            captured_at = datetime.now(timezone.utc).isoformat()

        # Combine text for extraction
        text = "\n\n".join(filter(None, [title, summary, full_content]))

        if not text.strip():
            continue

        items.append({
            "source_name": name,
            "source_url": link,
            "title": title,
            "content": text,
            "url": link,
            "captured_at": captured_at,
        })

    log.info("rss.collected", source=name, items=len(items))
    return items
