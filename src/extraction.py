"""
extraction.py — LLM-based weather event extraction.

Given a piece of raw text from any source, uses the OpenAI API with
the linkage_map as context to extract structured weather events.

Returns a list of event dicts matching the canonical event schema.
"""

import json
import os
from pathlib import Path
from typing import Any

import structlog
from openai import OpenAI

log = structlog.get_logger(__name__)

# Paths
LINKAGE_MAP_PATH = Path("research/linkage_map.json")

# System prompt template
_SYSTEM_PROMPT = """You are an expert commodity meteorologist and markets analyst.
Your task is to extract structured weather events from the text provided and assess
their relevance to tradeable commodity markets.

You have access to the following weather → commodity linkage map, which defines
known causal mechanisms between weather events and commodity price effects:

{linkage_map}

For each distinct weather event you detect in the text, output a JSON object
with this exact schema. Output ONLY a JSON array — no prose, no markdown fences.

Event schema:
{{
  "headline": "string — 1 sentence, specific (region + event + commodity impact)",
  "summary": "string — 2–3 sentences explaining mechanism and likely market impact",
  "event_type": "one of: frost|freeze|drought|flood|hurricane|tropical_storm|heat_dome|cold_snap|monsoon_anomaly|ENSO_update|river_disruption|shipping_disruption|other",
  "regions": ["list of affected regions, matching linkage_map region names where possible"],
  "commodities_affected": ["list using format: 'Commodity (TICKER)' e.g. 'Arabica coffee (KC)'"],
  "expected_direction": "bullish | bearish | uncertain",
  "extraction_confidence": "high | medium | low",
  "linkage_ids": ["list of matching linkage_map linkage_id values, or [] if no match"],
  "raw_relevance_notes": "string — brief notes on why this matters or any uncertainty"
}}

Rules:
- Only extract events with a plausible commodity linkage. Skip pure weather reports with no market connection.
- If you are unsure of the commodity link, set extraction_confidence to 'low' and note the uncertainty.
- Do not invent specifics not present in the text. Mark inferences as uncertain.
- If the text contains no relevant weather events, return an empty array: []
- Be specific about regions — 'Brazil' is better than 'South America'; 'Minas Gerais' is better than 'Brazil'.
"""

_USER_PROMPT = """Analyze the following text and extract all commodity-relevant weather events.
Return ONLY a JSON array.

Source: {source_name}
URL: {source_url}
Captured at: {captured_at}

---
{text}
---"""


def load_linkage_map() -> str:
    """Load linkage map JSON as a compact string for injection into prompts."""
    path = LINKAGE_MAP_PATH
    if not path.exists():
        log.warning("linkage_map.not_found", path=str(path))
        return "[]"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Compact representation — drop verbose fields to save tokens
    compact = []
    for entry in data:
        compact.append({
            "linkage_id": entry["linkage_id"],
            "weather_event": entry["weather_event"],
            "region": entry["region"],
            "commodity": entry["commodity"],
            "season_window": entry["season_window"],
            "expected_price_direction": entry["expected_price_direction"],
            "mechanism": entry["mechanism"][:200],  # truncate for token efficiency
        })
    return json.dumps(compact, indent=None, separators=(",", ":"))


_linkage_map_cache: str | None = None


def _get_linkage_map() -> str:
    global _linkage_map_cache
    if _linkage_map_cache is None:
        _linkage_map_cache = load_linkage_map()
    return _linkage_map_cache


def extract_events(
    text: str,
    source_name: str,
    source_url: str,
    captured_at: str,
    model: str | None = None,
) -> list[dict[str, Any]]:
    """
    Use the LLM to extract structured weather events from text.

    Returns a (possibly empty) list of event dicts.
    Falls back gracefully if OPENAI_API_KEY is not set.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        log.warning("extraction.no_api_key", source=source_name)
        return []

    model = model or os.environ.get("OPENAI_MODEL", "gpt-4o")
    client = OpenAI(api_key=api_key)

    system_prompt = _SYSTEM_PROMPT.format(linkage_map=_get_linkage_map())
    user_prompt = _USER_PROMPT.format(
        source_name=source_name,
        source_url=source_url,
        captured_at=captured_at,
        text=text[:6000],  # stay within token budget
    )

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,  # low temperature for structured extraction
            max_tokens=2000,
            response_format={"type": "json_object"} if "gpt-4" in model else None,
        )
        raw = response.choices[0].message.content.strip()

        # Parse JSON array
        # The model may return {"events": [...]} or just [...]
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            log.error("extraction.json_parse_error", source=source_name, raw=raw[:300])
            return []

        if isinstance(parsed, dict):
            # Unwrap {"events": [...]} pattern
            events = parsed.get("events", parsed.get("items", list(parsed.values())[0] if parsed else []))
        elif isinstance(parsed, list):
            events = parsed
        else:
            log.warning("extraction.unexpected_format", source=source_name)
            return []

        # Validate and clean
        cleaned = []
        for evt in events:
            if not isinstance(evt, dict):
                continue
            if not evt.get("headline"):
                continue
            evt.setdefault("commodities_affected", [])
            evt.setdefault("regions", [])
            evt.setdefault("linkage_ids", [])
            evt.setdefault("extraction_confidence", "medium")
            evt.setdefault("expected_direction", "uncertain")
            cleaned.append(evt)

        log.info(
            "extraction.complete",
            source=source_name,
            events_found=len(cleaned),
        )
        return cleaned

    except Exception as exc:
        log.error("extraction.error", source=source_name, error=str(exc))
        return []
