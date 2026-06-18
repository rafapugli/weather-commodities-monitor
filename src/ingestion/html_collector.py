"""
html_collector.py — Polite HTML scraper for sources without RSS.

Respects robots.txt checks (caller's responsibility) and rate-limits.
Returns cleaned text suitable for LLM extraction.
"""

import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
import structlog
from bs4 import BeautifulSoup

log = structlog.get_logger(__name__)

_HEADERS = {
    "User-Agent": "WeatherCommoditiesMonitor/1.0 (+contact:rafapugli@gmail.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

_RATE_LIMIT_SECONDS = 3.0  # minimum seconds between requests to the same domain
_last_request_time: dict[str, float] = {}


def _rate_limit(domain: str):
    """Enforce polite rate limiting per domain."""
    last = _last_request_time.get(domain, 0)
    elapsed = time.time() - last
    if elapsed < _RATE_LIMIT_SECONDS:
        time.sleep(_RATE_LIMIT_SECONDS - elapsed)
    _last_request_time[domain] = time.time()


def _extract_text(html: str) -> str:
    """Extract readable text from HTML, stripping nav/footer boilerplate."""
    soup = BeautifulSoup(html, "lxml")
    # Remove navigation, footer, script, style
    for tag in soup(["nav", "footer", "script", "style", "header", "aside", "form"]):
        tag.decompose()
    # Prefer article/main content
    content = soup.find("article") or soup.find("main") or soup.find("body")
    if content is None:
        return soup.get_text(separator="\n", strip=True)[:5000]
    return content.get_text(separator="\n", strip=True)[:5000]


def collect_html(source: dict, timeout: int = 15) -> list[dict]:
    """
    Fetch a single HTML page and return it as a content dict.

    Returns a list containing 0 or 1 items (list for API consistency with RSS).
    """
    url = source.get("url", "")
    name = source.get("name", url)
    domain = urlparse(url).netloc

    _rate_limit(domain)

    try:
        with httpx.Client(headers=_HEADERS, follow_redirects=True, timeout=timeout) as client:
            resp = client.get(url)
            resp.raise_for_status()
    except Exception as exc:
        log.error("html.fetch_failed", source=name, url=url, error=str(exc))
        return []

    text = _extract_text(resp.text)
    if not text.strip():
        return []

    log.info("html.collected", source=name, chars=len(text))
    return [
        {
            "source_name": name,
            "source_url": url,
            "title": name,
            "content": text,
            "url": url,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
    ]
