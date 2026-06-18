"""
alerts.py — Email alert delivery for the Weather Commodities Monitor.

Sends formatted alerts via Gmail SMTP (configurable via .env).
Supports:
  - Immediate single-event alerts (High / Critical tier)
  - Daily digest (Medium+ events)
"""

import os
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import structlog

log = structlog.get_logger(__name__)

TIER_EMOJI = {
    "Critical": "🔴",
    "High": "🟠",
    "Medium": "🟡",
    "Low": "⚪",
    "Noise": "⚫",
}

DIRECTION_EMOJI = {
    "bullish": "📈",
    "bearish": "📉",
    "uncertain": "⚖️",
}


def _get_smtp_config() -> dict:
    return {
        "host": os.environ.get("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.environ.get("SMTP_PORT", "587")),
        "from_addr": os.environ.get("ALERT_EMAIL_FROM", ""),
        "password": os.environ.get("ALERT_EMAIL_PASSWORD", ""),
        "to_addr": os.environ.get("ALERT_EMAIL_TO", ""),
    }


def _send_email(subject: str, html_body: str, text_body: str) -> bool:
    """Send an email via configured SMTP. Returns True on success."""
    cfg = _get_smtp_config()
    if not cfg["from_addr"] or not cfg["password"] or not cfg["to_addr"]:
        log.warning("alerts.smtp_not_configured")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = cfg["from_addr"]
    msg["To"] = cfg["to_addr"]
    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(cfg["host"], cfg["port"]) as server:
            server.ehlo()
            server.starttls()
            server.login(cfg["from_addr"], cfg["password"])
            server.sendmail(cfg["from_addr"], [cfg["to_addr"]], msg.as_string())
        log.info("alerts.sent", subject=subject)
        return True
    except Exception as exc:
        log.error("alerts.send_failed", error=str(exc))
        return False


def format_event_text(event: dict) -> str:
    """Plain-text alert format for a single event."""
    tier = event.get("tier", "?")
    emoji = TIER_EMOJI.get(tier, "❔")
    dir_emoji = DIRECTION_EMOJI.get(event.get("expected_direction", "uncertain"), "⚖️")

    commodities = ", ".join(event.get("commodities_affected", []))
    regions = ", ".join(event.get("regions", []))
    sources_text = " | ".join(
        f"{s['name']}: {s['url']}" for s in event.get("sources", [])[:3]
    )
    score = event.get("composite_relevance", 0)

    top_subscores = sorted(
        event.get("subscores", {}).items(), key=lambda x: x[1], reverse=True
    )[:3]
    top_str = ", ".join(f"{k}:{v}" for k, v in top_subscores)

    return f"""{emoji} [{tier.upper()}] {event.get('headline', '')}

Commodities: {commodities or 'N/A'}   Direction: {dir_emoji} {event.get('expected_direction', '?').upper()}
Region: {regions or 'N/A'}
Score: {score}/100  ({top_str})
Status: {event.get('status', '?').upper()}

Why it matters:
{event.get('summary', '')}

Sources: {sources_text or 'N/A'}

---
Weather Commodities Monitor | {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}
"""


def format_event_html(event: dict) -> str:
    """HTML-formatted single event block."""
    tier = event.get("tier", "?")
    emoji = TIER_EMOJI.get(tier, "❔")
    dir_emoji = DIRECTION_EMOJI.get(event.get("expected_direction", "uncertain"), "⚖️")
    tier_colors = {
        "Critical": "#c0392b",
        "High": "#e67e22",
        "Medium": "#f39c12",
        "Low": "#95a5a6",
        "Noise": "#bdc3c7",
    }
    color = tier_colors.get(tier, "#7f8c8d")
    commodities = ", ".join(event.get("commodities_affected", []))
    regions = ", ".join(event.get("regions", []))
    score = event.get("composite_relevance", 0)

    sources_html = "".join(
        f'<a href="{s["url"]}">{s["name"]}</a>'
        + (f' <small>({s.get("captured_at","")[:10]})</small>' if s.get("captured_at") else "")
        + " &nbsp;"
        for s in event.get("sources", [])[:4]
    )

    subscores = event.get("subscores", {})
    subscore_rows = "".join(
        f"<tr><td style='padding:2px 8px;color:#555;'>{k}</td>"
        f"<td style='padding:2px 8px;font-weight:bold;'>{v}/100</td></tr>"
        for k, v in sorted(subscores.items(), key=lambda x: x[1], reverse=True)
    )

    return f"""
<div style="font-family:monospace;border-left:5px solid {color};padding:12px 16px;
            margin-bottom:20px;background:#fafafa;">
  <h3 style="margin:0 0 8px;color:{color};">{emoji} [{tier.upper()}] {event.get('headline','')}</h3>
  <table style="margin-bottom:8px;"><tr>
    <td><b>Commodities:</b> {commodities or 'N/A'}</td>
    <td style="padding-left:24px;"><b>Direction:</b> {dir_emoji} {event.get('expected_direction','?').upper()}</td>
    <td style="padding-left:24px;"><b>Score:</b> {score}/100</td>
    <td style="padding-left:24px;"><b>Status:</b> {event.get('status','?').upper()}</td>
  </tr></table>
  <p style="margin:4px 0;"><b>Region:</b> {regions or 'N/A'}</p>
  <p style="margin:8px 0;"><b>Why it matters:</b><br>{event.get('summary','')}</p>
  <details style="margin-top:8px;">
    <summary style="cursor:pointer;color:#666;">Sub-scores</summary>
    <table style="margin-top:4px;">{subscore_rows}</table>
  </details>
  <p style="margin:8px 0;font-size:0.9em;color:#555;"><b>Sources:</b> {sources_html or 'N/A'}</p>
</div>
"""


def send_alert(event: dict) -> bool:
    """
    Send a single-event immediate alert email.
    Returns True on success.
    """
    tier = event.get("tier", "Noise")
    emoji = TIER_EMOJI.get(tier, "❔")
    subject = f"{emoji} [{tier}] {event.get('headline', 'Weather Commodity Alert')}"

    text_body = format_event_text(event)
    html_body = f"""<!DOCTYPE html><html><body>
{format_event_html(event)}
<p style="font-size:0.8em;color:#aaa;">
  Weather Commodities Monitor &nbsp;|&nbsp;
  {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}
</p>
</body></html>"""

    return _send_email(subject, html_body, text_body)


def send_daily_digest(events: list[dict]) -> bool:
    """
    Send a digest email summarizing multiple events.
    Events should already be filtered to Medium+ tier, sorted by score.
    """
    if not events:
        log.info("alerts.digest_skipped_no_events")
        return True

    today = datetime.now(timezone.utc).strftime("%B %d, %Y")
    subject = f"🌦️ Commodity Weather Digest — {today} ({len(events)} events)"

    sections = "".join(format_event_html(e) for e in events[:20])
    html_body = f"""<!DOCTYPE html><html><body>
<h2 style="font-family:sans-serif;">🌦️ Commodity Weather Monitor — Daily Digest</h2>
<p style="font-family:sans-serif;color:#555;">{today} &nbsp;·&nbsp; {len(events)} events (Medium+)</p>
{sections}
<p style="font-size:0.8em;color:#aaa;font-family:monospace;">
  Generated by Weather Commodities Monitor &nbsp;|&nbsp;
  Scores are algorithmic — always verify against primary sources before trading.
</p>
</body></html>"""

    text_body = "\n\n".join(format_event_text(e) for e in events[:20])

    return _send_email(subject, html_body, text_body)
