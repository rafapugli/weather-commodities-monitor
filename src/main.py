"""
main.py — Entry point for the Weather Commodities Monitor pipeline.

Usage:
  python src/main.py --once       # Run the full pipeline once and exit
  python src/main.py --schedule   # Run on APScheduler (hourly by default)
  python src/main.py --backtest   # Replay fixtures from tests/fixtures/
  python src/main.py --digest     # Send the daily digest email immediately
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import structlog
import yaml
from dotenv import load_dotenv

# Load .env before anything else
load_dotenv()

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from extraction import extract_events
from scoring import score_event
from dedup import find_matching_event, build_canonical_event
from storage import EventStore
from alerts import send_alert, send_daily_digest

log = structlog.get_logger(__name__)

SOURCES_CONFIG = PROJECT_ROOT / "config" / "sources.yaml"
SCORING_CONFIG = PROJECT_ROOT / "config" / "scoring.yaml"
FIXTURES_DIR = PROJECT_ROOT / "tests" / "fixtures"


# ---- Source loading ----

def load_enabled_sources() -> list[dict]:
    with open(SOURCES_CONFIG, "r", encoding="utf-8") as f:
        sources = yaml.safe_load(f)
    return [s for s in sources if s.get("enabled", False)]


# ---- Ingestion ----

def ingest_source(source: dict) -> list[dict]:
    """Dispatch to the correct collector based on access_method."""
    method = source.get("access_method", "html")

    if method == "rss":
        from ingestion.rss_collector import collect_rss
        return collect_rss(source)

    elif method == "html":
        from ingestion.html_collector import collect_html
        return collect_html(source)

    elif method == "api":
        name = source.get("name", "")
        if "Open-Meteo" in name:
            from ingestion.api_collector import collect_open_meteo
            return collect_open_meteo()
        elif "Drought Monitor" in name:
            from ingestion.api_collector import collect_noaa_drought
            return collect_noaa_drought()
        elif "NHC" in name or "Hurricane" in name:
            from ingestion.api_collector import collect_noaa_nhc_rss
            return collect_noaa_nhc_rss()
        else:
            log.warning("ingest.unknown_api_source", source=name)
            return []

    elif method == "youtube":
        log.info("ingest.youtube_not_implemented", source=source.get("name"))
        return []

    elif method == "x":
        log.info("ingest.x_not_implemented", source=source.get("name"))
        return []

    else:
        log.warning("ingest.unknown_method", method=method, source=source.get("name"))
        return []


# ---- Core pipeline ----

def run_pipeline(store: EventStore, dry_run: bool = False):
    """Full ingest → extract → score → store → alert cycle."""
    log.info("pipeline.start")
    sources = load_enabled_sources()
    if not sources:
        log.warning("pipeline.no_enabled_sources",
                    hint="Set enabled: true for sources in config/sources.yaml")
        return

    with open(SCORING_CONFIG, "r", encoding="utf-8") as f:
        scoring_cfg = yaml.safe_load(f)
    alert_dedup = scoring_cfg.get("alert_dedup", {})
    cooldown_hours = alert_dedup.get("cooldown_hours", 4)

    all_new_events = []

    for source in sources:
        name = source.get("name", "?")
        log.info("pipeline.ingesting", source=name)

        try:
            raw_items = ingest_source(source)
            store.update_source_health(name, "ok")
        except Exception as exc:
            log.error("pipeline.ingest_error", source=name, error=str(exc))
            store.update_source_health(name, "error", str(exc))
            continue

        for item in raw_items:
            # Extract events from this raw item
            extracted_events = extract_events(
                text=item["content"],
                source_name=item["source_name"],
                source_url=item["source_url"],
                captured_at=item["captured_at"],
            )

            for extracted in extracted_events:
                # Score the event
                scored = score_event(
                    extracted_event=extracted,
                    source_tier=source.get("reliability_tier", 2),
                    num_sources=1,
                )

                # Skip noise
                if scored.get("tier") == "Noise":
                    continue

                # Dedup / cluster
                recent_events = store.get_recent_events(limit=100, min_tier="Low")
                existing_id = find_matching_event(extracted, recent_events)
                existing_event = store.get_event(existing_id) if existing_id else None

                canonical = build_canonical_event(
                    extracted=extracted,
                    scored=scored,
                    source_name=item["source_name"],
                    source_url=item["source_url"],
                    captured_at=item["captured_at"],
                    snippet=item["content"][:500],
                    existing_event=existing_event,
                )

                if dry_run:
                    log.info("pipeline.dry_run_event",
                             tier=canonical["tier"],
                             score=canonical["composite_relevance"],
                             headline=canonical["headline"][:80])
                    all_new_events.append(canonical)
                    continue

                event_id = store.upsert_event(canonical)

                # Save provenance
                store.save_raw_capture(
                    event_id=event_id,
                    source_name=item["source_name"],
                    source_url=item["source_url"],
                    snippet=item["content"][:500],
                )

                # Alert if High/Critical and not yet alerted
                if canonical["tier"] in ("High", "Critical") and not canonical.get("alerted"):
                    if not dry_run:
                        sent = send_alert(canonical)
                        if sent:
                            store.mark_alerted(event_id, "email", canonical["tier"], canonical["composite_relevance"])
                    all_new_events.append(canonical)

    log.info("pipeline.complete", new_events=len(all_new_events))
    return all_new_events


def run_digest(store: EventStore):
    """Send the daily digest of Medium+ events."""
    events = store.get_recent_events(limit=50, min_tier="Medium")
    events_sorted = sorted(events, key=lambda e: e.get("composite_relevance", 0), reverse=True)
    log.info("digest.sending", event_count=len(events_sorted))
    send_daily_digest(events_sorted)


def run_backtest(store: EventStore):
    """Replay fixture files through the pipeline (dry run)."""
    if not FIXTURES_DIR.exists():
        log.warning("backtest.no_fixtures_dir", path=str(FIXTURES_DIR))
        return

    fixture_files = list(FIXTURES_DIR.glob("*.json"))
    if not fixture_files:
        log.warning("backtest.no_fixtures_found", path=str(FIXTURES_DIR))
        return

    log.info("backtest.start", fixtures=len(fixture_files))
    for fixture_path in fixture_files:
        with open(fixture_path, "r", encoding="utf-8") as f:
            fixture = json.load(f)

        log.info("backtest.processing", fixture=fixture_path.name)
        extracted_events = extract_events(
            text=fixture.get("content", ""),
            source_name=fixture.get("source_name", "fixture"),
            source_url=fixture.get("source_url", ""),
            captured_at=fixture.get("captured_at", datetime.now(timezone.utc).isoformat()),
        )

        for extracted in extracted_events:
            scored = score_event(extracted_event=extracted)
            log.info(
                "backtest.result",
                fixture=fixture_path.name,
                tier=scored["tier"],
                score=scored["composite_relevance"],
                headline=extracted.get("headline", "")[:80],
            )


# ---- Scheduler ----

def start_scheduler(poll_interval_minutes: int = 60):
    """Start APScheduler with the configured poll interval."""
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.interval import IntervalTrigger
    from apscheduler.triggers.cron import CronTrigger
    import yaml

    store = EventStore(db_path=PROJECT_ROOT / os.environ.get("DB_PATH", "data/events.db"))
    with open(SCORING_CONFIG, "r", encoding="utf-8") as f:
        scoring_cfg = yaml.safe_load(f)
    digest_cfg = scoring_cfg.get("digest", {})
    digest_time = digest_cfg.get("send_time", "07:00").split(":")

    scheduler = BlockingScheduler(timezone=digest_cfg.get("timezone", "America/New_York"))

    # Main pipeline — hourly (or configured interval)
    scheduler.add_job(
        lambda: run_pipeline(store),
        trigger=IntervalTrigger(minutes=poll_interval_minutes),
        id="pipeline",
        name="Main pipeline",
        misfire_grace_time=300,
    )

    # Daily digest
    if digest_cfg.get("enabled", True):
        scheduler.add_job(
            lambda: run_digest(store),
            trigger=CronTrigger(hour=int(digest_time[0]), minute=int(digest_time[1])),
            id="daily_digest",
            name="Daily digest",
            misfire_grace_time=3600,
        )

    log.info("scheduler.start",
             poll_interval_minutes=poll_interval_minutes,
             digest_time=digest_cfg.get("send_time"))
    scheduler.start()


# ---- CLI ----

def main():
    parser = argparse.ArgumentParser(description="Weather Commodities Monitor")
    parser.add_argument("--once", action="store_true", help="Run pipeline once and exit")
    parser.add_argument("--schedule", action="store_true", help="Run on schedule (hourly)")
    parser.add_argument("--backtest", action="store_true", help="Replay test fixtures")
    parser.add_argument("--digest", action="store_true", help="Send daily digest now")
    parser.add_argument("--dry-run", action="store_true", help="Run without writing to DB or sending emails")
    args = parser.parse_args()

    db_path = PROJECT_ROOT / os.environ.get("DB_PATH", "data/events.db")
    store = EventStore(db_path=db_path)

    if args.backtest:
        run_backtest(store)
    elif args.digest:
        run_digest(store)
    elif args.once:
        run_pipeline(store, dry_run=args.dry_run)
    elif args.schedule:
        interval = int(os.environ.get("POLL_INTERVAL_MINUTES", "60"))
        start_scheduler(interval)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
