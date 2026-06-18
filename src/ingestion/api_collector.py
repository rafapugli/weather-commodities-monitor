"""
api_collector.py — Collectors for official data APIs.

Covers:
  - Open-Meteo: point-based weather forecast + anomaly for key commodity regions
  - NOAA US Drought Monitor (USDM JSON API)
  - NOAA NHC: Atlantic/Pacific hurricane feeds (RSS)
"""

import json
from datetime import datetime, timezone
from typing import Any

import httpx
import structlog

log = structlog.get_logger(__name__)

_HEADERS = {
    "User-Agent": "WeatherCommoditiesMonitor/1.0 (+contact:rafapugli@gmail.com)"
}

# Key commodity region coordinates for Open-Meteo queries
COMMODITY_REGIONS = [
    {"name": "Iowa corn belt (Ames, IA)", "lat": 41.99, "lon": -93.62, "commodities": ["corn", "soybeans"]},
    {"name": "Brazil arabica belt (Belo Horizonte, MG)", "lat": -19.92, "lon": -43.94, "commodities": ["coffee"]},
    {"name": "Brazil Center-South sugarcane (Ribeirão Preto, SP)", "lat": -21.17, "lon": -47.81, "commodities": ["sugar"]},
    {"name": "West Africa cocoa (Abidjan, Ivory Coast)", "lat": 5.36, "lon": -4.00, "commodities": ["cocoa"]},
    {"name": "Pampas soybeans (Rosario, Argentina)", "lat": -32.95, "lon": -60.66, "commodities": ["soybeans", "corn"]},
    {"name": "Black Sea wheat (Krasnodar, Russia)", "lat": 45.04, "lon": 38.98, "commodities": ["wheat"]},
    {"name": "Texas cotton (Lubbock, TX)", "lat": 33.58, "lon": -101.85, "commodities": ["cotton"]},
    {"name": "Florida citrus (Orlando, FL)", "lat": 28.54, "lon": -81.38, "commodities": ["OJ"]},
    {"name": "Vietnam coffee (Buon Ma Thuot)", "lat": 12.67, "lon": 108.05, "commodities": ["coffee"]},
]


def collect_open_meteo(days_ahead: int = 7) -> list[dict]:
    """
    Fetch 7-day temperature and precipitation forecast for key commodity regions.
    Returns a list of content dicts ready for extraction.
    """
    results = []
    base_url = "https://api.open-meteo.com/v1/forecast"
    captured_at = datetime.now(timezone.utc).isoformat()

    for region in COMMODITY_REGIONS:
        params = {
            "latitude": region["lat"],
            "longitude": region["lon"],
            "daily": [
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_sum",
                "soil_moisture_0_to_7cm_max",
            ],
            "forecast_days": days_ahead,
            "timezone": "UTC",
        }

        try:
            with httpx.Client(headers=_HEADERS, timeout=15) as client:
                resp = client.get(base_url, params=params)
                resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            log.error("open_meteo.fetch_failed", region=region["name"], error=str(exc))
            continue

        daily = data.get("daily", {})
        dates = daily.get("time", [])
        max_temps = daily.get("temperature_2m_max", [])
        min_temps = daily.get("temperature_2m_min", [])
        precip = daily.get("precipitation_sum", [])

        # Build a human-readable summary for LLM extraction
        lines = [f"7-day weather forecast for {region['name']} (linked commodities: {', '.join(region['commodities'])})"]
        for i, date in enumerate(dates):
            t_max = max_temps[i] if i < len(max_temps) else "?"
            t_min = min_temps[i] if i < len(min_temps) else "?"
            ppt = precip[i] if i < len(precip) else "?"
            lines.append(f"  {date}: max={t_max}°C, min={t_min}°C, precip={ppt}mm")

        content = "\n".join(lines)
        results.append({
            "source_name": f"Open-Meteo API — {region['name']}",
            "source_url": "https://open-meteo.com/",
            "title": f"Weather forecast: {region['name']}",
            "content": content,
            "url": "https://open-meteo.com/",
            "captured_at": captured_at,
        })

    log.info("open_meteo.collected", regions=len(results))
    return results


def collect_noaa_drought() -> list[dict]:
    """
    Fetch current US Drought Monitor percentages via USDM API.
    Returns a single content dict summarizing the current drought picture.
    """
    url = "https://usdm.climate.gov/api/usdmstatistics/current"
    captured_at = datetime.now(timezone.utc).isoformat()

    try:
        with httpx.Client(headers=_HEADERS, timeout=15) as client:
            resp = client.get(url)
            resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        log.error("drought_monitor.fetch_failed", error=str(exc))
        return []

    # Summarize drought statistics
    lines = ["US Drought Monitor — Current Week Summary"]
    try:
        for stat in data.get("USStatistics", {}).get("category", []):
            label = stat.get("label", "?")
            pct = stat.get("percentageByArea", "?")
            lines.append(f"  {label}: {pct}% of US area")

        # Commodity area percentages if available
        commodity_stats = data.get("CommodityStatistics", {})
        for commodity, cats in commodity_stats.items():
            if isinstance(cats, list):
                d3_d4 = sum(
                    float(c.get("percentageByArea", 0))
                    for c in cats
                    if c.get("label") in ("D3", "D4")
                )
                if d3_d4 > 5:
                    lines.append(f"  {commodity} in D3–D4 drought: {d3_d4:.1f}% of area")
    except Exception as exc:
        log.warning("drought_monitor.parse_error", error=str(exc))
        lines.append("  [Parse error — check raw data]")

    content = "\n".join(lines)
    return [
        {
            "source_name": "NOAA US Drought Monitor",
            "source_url": "https://droughtmonitor.unl.edu/",
            "title": "US Drought Monitor current statistics",
            "content": content,
            "url": "https://droughtmonitor.unl.edu/",
            "captured_at": captured_at,
        }
    ]


def collect_noaa_nhc_rss() -> list[dict]:
    """
    Fetch NOAA NHC Atlantic hurricane RSS feed.
    Only returns content if there are active advisories.
    """
    import feedparser

    urls = {
        "NHC Atlantic": "https://www.nhc.noaa.gov/index-at.xml",
        "NHC Eastern Pacific": "https://www.nhc.noaa.gov/index-ep.xml",
    }

    results = []
    for source_name, url in urls.items():
        try:
            feed = feedparser.parse(url, agent="WeatherCommoditiesMonitor/1.0")
        except Exception as exc:
            log.error("nhc_rss.fetch_failed", source=source_name, error=str(exc))
            continue

        if not feed.entries:
            continue

        # Only include if storm-related content
        storm_entries = [
            e for e in feed.entries
            if any(kw in (e.get("title", "") + e.get("summary", "")).lower()
                   for kw in ["hurricane", "tropical storm", "depression", "advisory", "warning"])
        ]

        if not storm_entries:
            continue

        for entry in storm_entries[:5]:
            title = entry.get("title", "")
            summary = entry.get("summary", "")
            link = entry.get("link", url)
            content = f"{title}\n\n{summary}"

            results.append({
                "source_name": source_name,
                "source_url": link,
                "title": title,
                "content": content,
                "url": link,
                "captured_at": datetime.now(timezone.utc).isoformat(),
            })

    log.info("nhc_rss.collected", items=len(results))
    return results
