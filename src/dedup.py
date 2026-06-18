"""
dedup.py — Event deduplication and lifecycle management.

Clusters related events (same type + region + commodity reported within
cluster_window_hours) into a single record with multiple sources.
Updates lifecycle status (new → developing → peaking → resolved).
"""

import json
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import structlog
import yaml

log = structlog.get_logger(__name__)

SCORING_CONFIG_PATH = Path("config/scoring.yaml")


def _load_dedup_config() -> dict:
    with open(SCORING_CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg.get("deduplication", {})


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_region(region: str) -> str:
    """Coarse-normalize region strings for clustering."""
    r = region.lower()
    if any(k in r for k in ["minas gerais", "sao paulo", "são paulo", "brazil", "brasil"]):
        return "brazil"
    if any(k in r for k in ["ivory coast", "côte d'ivoire", "cote d'ivoire", "ghana", "west africa"]):
        return "west_africa"
    if any(k in r for k in ["gulf of mexico", "gulf coast", "louisiana", "texas gulf"]):
        return "gulf_of_mexico"
    if any(k in r for k in ["argentina", "pampas"]):
        return "argentina"
    if any(k in r for k in ["russia", "ukraine", "black sea"]):
        return "black_sea"
    if any(k in r for k in ["iowa", "illinois", "indiana", "nebraska", "corn belt"]):
        return "us_corn_belt"
    if any(k in r for k in ["florida"]):
        return "florida"
    if "vietnam" in r:
        return "vietnam"
    if "panama" in r:
        return "panama"
    if "mississippi" in r:
        return "mississippi_river"
    return r.strip().replace(" ", "_").replace(",", "")


def normalize_event_type(event_type: str) -> str:
    """Normalize event types for clustering."""
    m = {
        "freeze": "frost",
        "cold_snap": "frost",
        "heat_dome": "heat",
        "extreme_heat": "heat",
        "tropical_storm": "hurricane",
        "tropical_cyclone": "hurricane",
        "shipping_disruption": "river_disruption",
    }
    return m.get(event_type.lower(), event_type.lower())


def find_matching_event(
    candidate: dict,
    existing_events: list[dict],
    cluster_window_hours: int = 24,
) -> str | None:
    """
    Find an existing event that should be clustered with the candidate.
    Returns the event_id of the match, or None.
    """
    candidate_type = normalize_event_type(candidate.get("event_type", ""))
    candidate_regions = {normalize_region(r) for r in candidate.get("regions", [])}
    candidate_commodities = set(candidate.get("commodities_affected", []))
    cutoff = _utcnow() - timedelta(hours=cluster_window_hours)

    for existing in existing_events:
        # Check time window
        try:
            existing_time = datetime.fromisoformat(existing["detected_at"])
            if existing_time.tzinfo is None:
                existing_time = existing_time.replace(tzinfo=timezone.utc)
            if existing_time < cutoff:
                continue
        except (KeyError, ValueError):
            continue

        # Check status — don't cluster into resolved events
        if existing.get("status") == "resolved":
            continue

        # Check event type
        existing_type = normalize_event_type(existing.get("event_type", ""))
        if existing_type != candidate_type:
            continue

        # Check region overlap
        existing_regions = {normalize_region(r) for r in existing.get("regions", [])}
        if not candidate_regions.intersection(existing_regions):
            continue

        # Check commodity overlap
        existing_commodities = set(existing.get("commodities_affected", []))
        if candidate_commodities and existing_commodities:
            if not candidate_commodities.intersection(existing_commodities):
                continue

        return existing["event_id"]

    return None


def merge_sources(existing_sources: list[dict], new_sources: list[dict]) -> list[dict]:
    """Merge source lists, deduplicating by URL."""
    seen_urls = {s["url"] for s in existing_sources}
    merged = list(existing_sources)
    for src in new_sources:
        if src.get("url") not in seen_urls:
            merged.append(src)
            seen_urls.add(src.get("url"))
    return merged


def determine_lifecycle_status(
    current_status: str,
    num_sources: int,
    composite_score: float,
    hours_since_first_detected: float,
) -> str:
    """
    Update lifecycle status based on current state.
    new → developing → peaking → resolved
    """
    if current_status == "resolved":
        return "resolved"

    if num_sources >= 3 and composite_score >= 70:
        return "peaking"
    elif num_sources >= 2 or hours_since_first_detected > 6:
        return "developing"
    else:
        return "new"


def build_canonical_event(
    extracted: dict,
    scored: dict,
    source_name: str,
    source_url: str,
    captured_at: str,
    snippet: str,
    existing_event: dict | None = None,
) -> dict:
    """
    Build or update the canonical event record.

    If existing_event is None, creates a new record.
    If existing_event is provided, merges the new information.
    """
    now_iso = _utcnow().isoformat()

    new_source = {
        "name": source_name,
        "url": source_url,
        "captured_at": captured_at,
        "snippet": snippet[:500],
    }

    if existing_event is None:
        # Create new event
        event_id = str(uuid.uuid4())
        sources = [new_source]
        hours_since = 0.0
        event = {
            "event_id": event_id,
            "detected_at": captured_at or now_iso,
            "updated_at": now_iso,
            "headline": extracted.get("headline", ""),
            "summary": extracted.get("summary", ""),
            "event_type": extracted.get("event_type", "other"),
            "regions": extracted.get("regions", []),
            "commodities_affected": extracted.get("commodities_affected", []),
            "expected_direction": extracted.get("expected_direction", "uncertain"),
            "subscores": scored.get("subscores", {}),
            "composite_relevance": scored.get("composite_relevance", 0),
            "tier": scored.get("tier", "Noise"),
            "rationale": scored.get("rationale", ""),
            "status": "new",
            "sources": sources,
            "alerted": False,
        }
    else:
        # Update existing event
        event_id = existing_event["event_id"]
        sources = merge_sources(
            existing_event.get("sources", []),
            [new_source],
        )
        try:
            first_dt = datetime.fromisoformat(existing_event["detected_at"])
            if first_dt.tzinfo is None:
                first_dt = first_dt.replace(tzinfo=timezone.utc)
            hours_since = (_utcnow() - first_dt).total_seconds() / 3600
        except (KeyError, ValueError):
            hours_since = 0.0

        # Take the higher composite score
        composite = max(
            scored.get("composite_relevance", 0),
            existing_event.get("composite_relevance", 0),
        )
        tier = scored.get("tier") if scored.get("composite_relevance", 0) >= existing_event.get("composite_relevance", 0) else existing_event.get("tier")

        status = determine_lifecycle_status(
            existing_event.get("status", "new"),
            len(sources),
            composite,
            hours_since,
        )

        event = {
            **existing_event,
            "updated_at": now_iso,
            "composite_relevance": composite,
            "tier": tier,
            "rationale": scored.get("rationale", existing_event.get("rationale", "")),
            "subscores": scored.get("subscores", existing_event.get("subscores", {})),
            "status": status,
            "sources": sources,
        }

    return event
