"""
tests/test_scoring.py — Golden-case unit tests for the scoring module.

Run with: pytest tests/test_scoring.py -v

Golden cases:
  - Brazil July frost + arabica → must score Critical (≥85) or override to High
  - Gulf Cat4 hurricane → must score Critical
  - Florida freeze → must score High+
  - Strong El Niño ENSO update → must score High+
  - Mild US rain event → must score ≤ Low (≤44)
  - Argentine Pampas drought in Jan → must score ≥ Medium
"""

import sys
from pathlib import Path

# Ensure src is on path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scoring import score_event


# ---- Golden cases ----

def test_brazil_july_frost_arabica_critical():
    """Brazil arabica frost in July during sensitivity window → Critical or High"""
    event = {
        "headline": "Severe frost hits Minas Gerais arabica belt, temperatures drop to -5°C",
        "summary": "A strong frost event in July struck Brazil's primary arabica belt in Minas Gerais. Temperatures fell to -5°C, well below the -2°C damage threshold. Early estimates suggest 20-30% of trees may be affected. Prices spiked immediately on ICE.",
        "event_type": "frost",
        "regions": ["Brazil — Minas Gerais arabica belt"],
        "commodities_affected": ["Arabica coffee (KC)"],
        "expected_direction": "bullish",
        "extraction_confidence": "high",
        "linkage_ids": ["brazil-frost-arabica-coffee"],
    }
    result = score_event(
        extracted_event=event,
        source_tier=1,
        num_sources=3,
        severity_pct=0.92,
        in_season_window=True,
        already_forecasted=False,
        persistence_days=90,
    )
    print(f"\nBrazil frost score: {result['composite_relevance']} (tier: {result['tier']})")
    assert result["tier"] in ("Critical", "High"), f"Expected Critical or High, got {result['tier']}"
    assert result["composite_relevance"] >= 70, f"Score too low: {result['composite_relevance']}"


def test_gulf_cat4_hurricane_critical():
    """Gulf of Mexico Cat 4 hurricane → Critical"""
    event = {
        "headline": "Category 4 Hurricane strikes Gulf of Mexico, 95% of crude production shut in",
        "summary": "A Category 4 hurricane has made landfall on the Louisiana Gulf Coast. NHC reports 95% of Gulf of Mexico offshore crude production shut in. At least 8 refineries have reduced or halted operations. Energy infrastructure at significant risk.",
        "event_type": "hurricane",
        "regions": ["Gulf of Mexico", "Louisiana Gulf Coast"],
        "commodities_affected": ["WTI crude (CL)", "Gasoline/RBOB (RB)", "US natural gas (NG)"],
        "expected_direction": "bullish",
        "extraction_confidence": "high",
        "linkage_ids": ["gulf-mexico-hurricane-crude-oil-gas"],
    }
    result = score_event(
        extracted_event=event,
        source_tier=1,
        num_sources=5,
        severity_pct=0.95,
        in_season_window=True,
        already_forecasted=False,
        persistence_days=7,
    )
    print(f"\nGulf Cat4 hurricane score: {result['composite_relevance']} (tier: {result['tier']})")
    assert result["tier"] == "Critical", f"Expected Critical, got {result['tier']}"
    assert result["composite_relevance"] >= 85


def test_florida_freeze_high():
    """Florida hard freeze below 28°F → High or Critical"""
    event = {
        "headline": "Florida hard freeze: temperatures drop to 22°F in citrus belt for 6 hours",
        "summary": "A hard freeze event has hit Florida's Indian River citrus district with temperatures falling to 22°F (-5.5°C) for more than 6 hours. This is well below the 28°F fruit damage threshold. FCOJ prices rallied sharply.",
        "event_type": "freeze",
        "regions": ["Florida", "Florida citrus belt"],
        "commodities_affected": ["FCOJ (OJ — ICE NY)"],
        "expected_direction": "bullish",
        "extraction_confidence": "high",
        "linkage_ids": ["florida-freeze-oj"],
    }
    result = score_event(
        extracted_event=event,
        source_tier=1,
        num_sources=2,
        severity_pct=0.85,
        in_season_window=True,
        already_forecasted=False,
        persistence_days=1,
    )
    print(f"\nFlorida freeze score: {result['composite_relevance']} (tier: {result['tier']})")
    assert result["tier"] in ("High", "Critical"), f"Expected High or Critical, got {result['tier']}"
    assert result["composite_relevance"] >= 70


def test_strong_el_nino_high():
    """Strong El Niño (ONI > 1.5) update → High"""
    event = {
        "headline": "NOAA confirms strong El Niño: ONI reaches +1.8°C, multi-commodity implications",
        "summary": "NOAA CPC has confirmed a strong El Niño event with the Oceanic Niño Index reaching +1.8°C. This is the strongest El Niño since 2015/16. Implications include drought risk for Vietnam coffee, West Africa cocoa, Panama Canal water levels, and India sugar monsoon.",
        "event_type": "ENSO_update",
        "regions": ["global", "Vietnam", "West Africa", "Panama", "India"],
        "commodities_affected": ["Arabica coffee (KC)", "Robusta coffee (RC)", "Cocoa (CC)", "Raw sugar (SB)"],
        "expected_direction": "bullish",
        "extraction_confidence": "high",
        "linkage_ids": ["enso-el-nino-cross-commodity", "vietnam-drought-robusta-coffee", "west-africa-drought-cocoa"],
    }
    result = score_event(
        extracted_event=event,
        source_tier=1,
        num_sources=2,
        severity_pct=0.80,
        in_season_window=True,
        already_forecasted=False,
        persistence_days=180,
    )
    print(f"\nStrong El Niño score: {result['composite_relevance']} (tier: {result['tier']})")
    assert result["tier"] in ("High", "Critical"), f"Expected High or Critical, got {result['tier']}"
    assert result["composite_relevance"] >= 70


def test_mild_rain_noise():
    """Normal mid-season rain in a non-critical region → Noise or Low"""
    event = {
        "headline": "Light rain forecast for central Iowa this week",
        "summary": "A mild cold front will bring 0.3 inches of rain to central Iowa over the next 48 hours. Temperatures remain near normal. No drought concern.",
        "event_type": "other",
        "regions": ["Iowa"],
        "commodities_affected": ["Corn (ZC — CBOT)"],
        "expected_direction": "uncertain",
        "extraction_confidence": "low",
        "linkage_ids": [],
    }
    result = score_event(
        extracted_event=event,
        source_tier=3,
        num_sources=1,
        severity_pct=0.10,
        in_season_window=False,
        already_forecasted=True,
        persistence_days=1,
    )
    print(f"\nMild Iowa rain score: {result['composite_relevance']} (tier: {result['tier']})")
    assert result["tier"] in ("Noise", "Low"), f"Expected Noise or Low, got {result['tier']}"
    assert result["composite_relevance"] <= 44


def test_argentina_pampas_drought_medium():
    """Argentine Pampas drought during growing season → at least Medium"""
    event = {
        "headline": "La Niña-driven drought deepens in Argentine Pampas, soybean crop at risk",
        "summary": "Drought conditions are intensifying across the Argentine Pampas as La Niña suppresses rainfall. Key soy and corn growing provinces of Córdoba and Santa Fe are in the driest period since 2012. USDA attaché has begun revising production estimates.",
        "event_type": "drought",
        "regions": ["Argentina", "Argentine Pampas", "Córdoba", "Santa Fe"],
        "commodities_affected": ["Soybeans (ZS — CBOT)", "Corn (ZC — CBOT)"],
        "expected_direction": "bullish",
        "extraction_confidence": "high",
        "linkage_ids": ["argentina-la-nina-drought-soybeans", "enso-la-nina-cross-commodity"],
    }
    result = score_event(
        extracted_event=event,
        source_tier=2,
        num_sources=2,
        severity_pct=0.70,
        in_season_window=True,
        already_forecasted=False,
        persistence_days=60,
    )
    print(f"\nArgentina Pampas drought score: {result['composite_relevance']} (tier: {result['tier']})")
    assert result["tier"] in ("Medium", "High", "Critical"), f"Expected Medium+, got {result['tier']}"
    assert result["composite_relevance"] >= 45


def test_west_africa_cocoa_drought_high():
    """El Niño-driven West Africa cocoa drought → High or Critical"""
    event = {
        "headline": "El Niño-driven drought threatens Ivory Coast and Ghana cocoa crop",
        "summary": "Extended dry conditions linked to El Niño are stressing cocoa trees across the Ivory Coast and Ghana cocoa belt. Rainfall is 40% below normal for the November-January period. ICCO estimates a potential supply deficit of 150,000 tonnes.",
        "event_type": "drought",
        "regions": ["Ivory Coast", "Ghana", "West Africa cocoa belt"],
        "commodities_affected": ["Cocoa (CC — ICE NY)", "Cocoa (LCC — ICE Europe)"],
        "expected_direction": "bullish",
        "extraction_confidence": "high",
        "linkage_ids": ["west-africa-drought-cocoa", "enso-el-nino-cross-commodity"],
    }
    result = score_event(
        extracted_event=event,
        source_tier=1,
        num_sources=3,
        severity_pct=0.82,
        in_season_window=True,
        already_forecasted=False,
        persistence_days=45,
    )
    print(f"\nWest Africa cocoa drought score: {result['composite_relevance']} (tier: {result['tier']})")
    assert result["tier"] in ("High", "Critical"), f"Expected High or Critical, got {result['tier']}"
    assert result["composite_relevance"] >= 70
