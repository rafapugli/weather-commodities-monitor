"""
scoring.py — Relevance scoring for extracted weather events.

Implements the rubric defined in config/scoring.yaml:
  - 7 weighted factors → composite score 0–100
  - Composite mapped to tier (Critical / High / Medium / Low / Noise)
  - Override rules for known high-impact pattern templates
  - Rationale string generated for transparency
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import structlog
import yaml

log = structlog.get_logger(__name__)

SCORING_CONFIG_PATH = Path("config/scoring.yaml")
LINKAGE_MAP_PATH = Path("research/linkage_map.json")

_scoring_config: dict | None = None
_linkage_map: list | None = None


def _load_scoring_config() -> dict:
    global _scoring_config
    if _scoring_config is None:
        with open(SCORING_CONFIG_PATH, "r", encoding="utf-8") as f:
            _scoring_config = yaml.safe_load(f)
    return _scoring_config


def _load_linkage_map() -> list:
    global _linkage_map
    if _linkage_map is None:
        with open(LINKAGE_MAP_PATH, "r", encoding="utf-8") as f:
            _linkage_map = json.load(f)
    return _linkage_map


def score_event(
    extracted_event: dict,
    source_tier: int = 2,
    num_sources: int = 1,
    severity_pct: float | None = None,  # 0–1, e.g. 0.8 = top-80th-pct event
    in_season_window: bool | None = None,
    already_forecasted: bool | None = None,
    persistence_days: int | None = None,
) -> dict[str, Any]:
    """
    Score a single extracted event dict.

    Parameters:
        extracted_event: output from extraction.py
        source_tier: reliability tier (1, 2, or 3) of primary source
        num_sources: number of independent sources reporting this event
        severity_pct: how extreme the event is, as a percentile (0–1).
                      If None, inferred from event keywords.
        in_season_window: True if event hits a mapped sensitivity window.
                          If None, inferred from event_type and linked map entry.
        already_forecasted: True if the event was in CPC/ECMWF consensus beforehand.
        persistence_days: expected duration in days (None = assume 1)

    Returns:
        dict with subscores, composite_relevance, tier, and rationale.
    """
    cfg = _load_scoring_config()
    factors = cfg["scoring_factors"]
    tiers = cfg["alert_tiers"]

    # ---- 1. Commodity materiality ----
    linkage_ids = extracted_event.get("linkage_ids", [])
    commodities = extracted_event.get("commodities_affected", [])
    lm = _load_linkage_map()
    linked_entries = [e for e in lm if e["linkage_id"] in linkage_ids]
    confidence_map = {"high": 1.0, "medium-high": 0.8, "medium": 0.6, "low": 0.4}

    if linked_entries:
        avg_confidence = sum(
            confidence_map.get(e.get("confidence", "medium"), 0.6) for e in linked_entries
        ) / len(linked_entries)
        num_commodities = len(set(c for e in linked_entries for c in e.get("commodity", [])))
        mat_score = min(100, 40 + int(avg_confidence * 30) + min(30, num_commodities * 10))
    elif commodities:
        mat_score = 40  # extractable commodities but no exact linkage match
    else:
        mat_score = 15  # no commodity linkage found
    ext_confidence = extracted_event.get("extraction_confidence", "medium")
    if ext_confidence == "low":
        mat_score = int(mat_score * 0.6)

    # ---- 2. Severity / anomaly ----
    if severity_pct is not None:
        sev_score = int(severity_pct * 100)
    else:
        # Infer from extraction text keywords
        headline = (extracted_event.get("headline", "") + " " + extracted_event.get("summary", "")).lower()
        if any(k in headline for k in ["record", "historic", "unprecedented", "catastrophic", "extreme", "category 4", "category 5"]):
            sev_score = 90
        elif any(k in headline for k in ["severe", "major", "significant", "category 3", "d4", "d3"]):
            sev_score = 72
        elif any(k in headline for k in ["moderate", "notable", "category 2", "d2"]):
            sev_score = 55
        elif any(k in headline for k in ["minor", "slight", "d1", "category 1", "tropical storm"]):
            sev_score = 35
        else:
            sev_score = 45  # default: unknown

    # ---- 3. Timing / phenology ----
    if in_season_window is not None:
        timing_score = 85 if in_season_window else 20
    else:
        # Check linkage map season windows against current month
        current_month = datetime.now(timezone.utc).month
        month_abbr = ["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"]
        current_month_abbr = month_abbr[current_month - 1]
        in_window = False
        for entry in linked_entries:
            window = entry.get("season_window", "").lower()
            if current_month_abbr in window or "year-round" in window:
                in_window = True
                break
        timing_score = 75 if in_window else 35

    # ---- 4. Surprise vs. priced-in ----
    if already_forecasted is True:
        surprise_score = 25
    elif already_forecasted is False:
        surprise_score = 75
    else:
        headline = extracted_event.get("headline", "").lower()
        if any(k in headline for k in ["unexpected", "surprise", "shock", "unprecedented"]):
            surprise_score = 80
        elif any(k in headline for k in ["forecast", "expected", "anticipated", "predicted"]):
            surprise_score = 30
        else:
            surprise_score = 55  # default: partial uncertainty

    # ---- 5. Geographic concentration ----
    geo_scores = {
        "brazil-frost-arabica-coffee": 85,  # ~35–40% global arabica
        "west-africa-drought-cocoa": 90,    # ~65% global supply
        "west-africa-excess-rain-cocoa-black-pod": 90,
        "gulf-mexico-hurricane-crude-oil-gas": 80,  # ~17% US crude + ~45% refining
        "india-monsoon-deficit-sugar": 75,
        "argentina-la-nina-drought-soybeans": 80,
        "black-sea-wheat-drought-heat": 80,
        "panama-canal-drought-lng-shipping": 75,
        "enso-el-nino-cross-commodity": 85,
        "enso-la-nina-cross-commodity": 80,
    }
    if linked_entries:
        geo_score = max(
            (geo_scores.get(lid, 50) for lid in linkage_ids if lid in geo_scores),
            default=50,
        )
    elif commodities:
        geo_score = 40
    else:
        geo_score = 25

    # ---- 6. Source credibility & corroboration ----
    tier_base = {1: 70, 2: 50, 3: 30}.get(source_tier, 40)
    source_bonus = min(30, (num_sources - 1) * 15)
    cred_score = min(100, tier_base + source_bonus)

    # ---- 7. Persistence / trend ----
    if persistence_days is None:
        headline = extracted_event.get("headline", "").lower()
        if any(k in headline for k in ["la niña", "el niño", "enso", "season", "drought monitor", "developing"]):
            persistence_days = 90
        elif any(k in headline for k in ["week", "pattern", "ridge", "blocking"]):
            persistence_days = 14
        else:
            persistence_days = 2
    if persistence_days >= 60:
        pers_score = 95
    elif persistence_days >= 14:
        pers_score = 75
    elif persistence_days >= 7:
        pers_score = 55
    elif persistence_days >= 3:
        pers_score = 35
    else:
        pers_score = 20

    # ---- Composite (weighted sum) ----
    weights = {f: cfg["scoring_factors"][f]["weight"] for f in cfg["scoring_factors"]}
    subscores = {
        "materiality": mat_score,
        "severity": sev_score,
        "timing": timing_score,
        "surprise": surprise_score,
        "concentration": geo_score,
        "credibility": cred_score,
        "persistence": pers_score,
    }
    composite = round(
        mat_score * weights["commodity_materiality"]
        + sev_score * weights["severity_anomaly"]
        + timing_score * weights["timing_phenology"]
        + surprise_score * weights["surprise_priced_in"]
        + geo_score * weights["geographic_concentration"]
        + cred_score * weights["source_credibility_corroboration"]
        + pers_score * weights["persistence_trend"],
        1,
    )

    # ---- Tier ----
    tier = "Noise"
    for tier_name, tier_cfg in tiers.items():
        lo, hi = tier_cfg["score_range"]
        if lo <= composite <= hi:
            tier = tier_name
            break

    # ---- Override rules ----
    tier = _apply_overrides(extracted_event, tier, linkage_ids, cfg)

    # ---- Rationale ----
    top_factors = sorted(subscores.items(), key=lambda x: x[1], reverse=True)[:3]
    top_str = "; ".join(f"{k}={v}" for k, v in top_factors)
    rationale = (
        f"Score {composite}/100 (tier: {tier}). "
        f"Top factors: {top_str}. "
        f"Linkages: {', '.join(linkage_ids) if linkage_ids else 'none matched'}. "
        f"Extraction confidence: {ext_confidence}."
    )

    return {
        "subscores": subscores,
        "composite_relevance": composite,
        "tier": tier,
        "rationale": rationale,
    }


def _apply_overrides(
    event: dict, tier: str, linkage_ids: list, cfg: dict
) -> str:
    """Apply scoring override rules from scoring.yaml."""
    tier_rank = {"Noise": 5, "Low": 4, "Medium": 3, "High": 2, "Critical": 1}
    headline = event.get("headline", "").lower()
    event_type = event.get("event_type", "")
    regions = " ".join(event.get("regions", [])).lower()

    upgrades = []

    if event_type in ("frost", "freeze") and "brazil" in regions:
        upgrades.append("High")

    if event_type in ("hurricane", "tropical_cyclone") and "gulf" in regions:
        if any(k in headline for k in ["category 4", "category 5", "cat 4", "cat 5"]):
            upgrades.append("Critical")
        elif any(k in headline for k in ["category 3", "cat 3"]):
            upgrades.append("Critical")
        else:
            upgrades.append("High")

    if event_type in ("freeze", "frost") and "florida" in regions:
        upgrades.append("High")

    if event_type == "ENSO_update" and any(k in headline for k in ["strong el niño", "el niño 1.5"]):
        upgrades.append("High")

    if event_type == "drought" and "argentina" in regions:
        upgrades.append("Medium")

    if upgrades:
        best_upgrade = min(upgrades, key=lambda t: tier_rank.get(t, 5))
        if tier_rank.get(best_upgrade, 5) < tier_rank.get(tier, 5):
            log.info("scoring.override_applied", from_tier=tier, to_tier=best_upgrade)
            return best_upgrade

    return tier
