"""
dashboard/app.py — Streamlit live dashboard for the Weather Commodities Monitor.

Run with: streamlit run dashboard/app.py

Features:
  - Live feed of recent events (sortable, filterable)
  - Event detail view with rationale and sub-scores
  - Historical archive with search
  - Developing situations watchlist
  - Source health panel
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# Path setup
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from storage import EventStore

DB_PATH = PROJECT_ROOT / "data" / "events.db"

# ---- Config ----
st.set_page_config(
    page_title="Weather Commodities Monitor",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded",
)

TIER_COLORS = {
    "Critical": "#c0392b",
    "High": "#e67e22",
    "Medium": "#f39c12",
    "Low": "#95a5a6",
    "Noise": "#bdc3c7",
}
TIER_EMOJI = {
    "Critical": "🔴",
    "High": "🟠",
    "Medium": "🟡",
    "Low": "⚪",
    "Noise": "⚫",
}
DIR_EMOJI = {"bullish": "📈", "bearish": "📉", "uncertain": "⚖️"}


@st.cache_resource
def get_store() -> EventStore:
    return EventStore(db_path=DB_PATH)


def load_events(min_tier: str = "Low", limit: int = 200) -> list[dict]:
    store = get_store()
    return store.get_recent_events(limit=limit, min_tier=min_tier)


def render_score_gauge(score: float) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            domain={"x": [0, 1], "y": [0, 1]},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1},
                "bar": {"color": "#e67e22"},
                "steps": [
                    {"range": [0, 20], "color": "#ecf0f1"},
                    {"range": [20, 45], "color": "#bdc3c7"},
                    {"range": [45, 70], "color": "#f39c12"},
                    {"range": [70, 85], "color": "#e67e22"},
                    {"range": [85, 100], "color": "#c0392b"},
                ],
            },
            title={"text": "Relevance Score"},
        )
    )
    fig.update_layout(height=200, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def render_subscore_bar(subscores: dict) -> go.Figure:
    labels = list(subscores.keys())
    values = list(subscores.values())
    colors = ["#c0392b" if v >= 80 else "#e67e22" if v >= 60 else "#f39c12" if v >= 40 else "#95a5a6" for v in values]
    fig = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            orientation="h",
            marker_color=colors,
            text=[f"{v}/100" for v in values],
            textposition="inside",
        )
    )
    fig.update_layout(
        xaxis={"range": [0, 100], "title": "Score"},
        yaxis={"title": ""},
        height=220,
        margin=dict(l=10, r=10, t=10, b=10),
        showlegend=False,
    )
    return fig


# ---- Sidebar ----
st.sidebar.title("🌦️ Weather Monitor")
st.sidebar.markdown("---")
page = st.sidebar.radio("View", ["Live Feed", "Watchlist", "Event Archive", "Source Health"])

# Filters
st.sidebar.markdown("### Filters")
tier_filter = st.sidebar.multiselect(
    "Tier",
    ["Critical", "High", "Medium", "Low"],
    default=["Critical", "High", "Medium"],
)
commodity_filter = st.sidebar.text_input("Commodity (partial match)", "")
region_filter = st.sidebar.text_input("Region (partial match)", "")

if st.sidebar.button("🔄 Refresh"):
    st.cache_data.clear()
    st.rerun()

# ---- Main ----

if page == "Live Feed":
    st.title("🌦️ Live Commodity Weather Feed")
    st.caption(f"Last refresh: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")

    events = load_events(min_tier="Low", limit=200)

    # Apply filters
    if tier_filter:
        events = [e for e in events if e.get("tier") in tier_filter]
    if commodity_filter:
        events = [e for e in events if commodity_filter.lower() in json.dumps(e.get("commodities_affected", [])).lower()]
    if region_filter:
        events = [e for e in events if region_filter.lower() in json.dumps(e.get("regions", [])).lower()]

    if not events:
        st.info("No events found matching your filters. Enable sources in `config/sources.yaml` and run the pipeline.")
    else:
        st.markdown(f"**{len(events)} events** matching filters")

        for event in events:
            tier = event.get("tier", "?")
            emoji = TIER_EMOJI.get(tier, "❔")
            color = TIER_COLORS.get(tier, "#7f8c8d")
            score = event.get("composite_relevance", 0)
            commodities = ", ".join(event.get("commodities_affected", []))
            direction = event.get("expected_direction", "uncertain")
            dir_e = DIR_EMOJI.get(direction, "⚖️")
            status = event.get("status", "new")
            detected = event.get("detected_at", "")[:16].replace("T", " ")

            with st.expander(
                f"{emoji} [{tier}] {event.get('headline', '')} — {score:.0f}/100",
                expanded=(tier in ("Critical", "High")),
            ):
                col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
                col1.markdown(f"**Commodities:** {commodities or 'N/A'}")
                col2.markdown(f"**Region:** {', '.join(event.get('regions', [])) or 'N/A'}")
                col3.markdown(f"**Direction:** {dir_e} {direction.upper()}")
                col4.markdown(f"**Status:** `{status.upper()}`")

                st.markdown(f"**Why it matters:** {event.get('summary', '')}")
                st.markdown(f"**Rationale:** *{event.get('rationale', '')}*")

                # Subscores
                subscores = event.get("subscores", {})
                if subscores:
                    st.plotly_chart(render_subscore_bar(subscores), use_container_width=True, key=f"bar_{event['event_id']}")

                # Sources
                sources = event.get("sources", [])
                if sources:
                    st.markdown("**Sources:**")
                    for s in sources[:5]:
                        st.markdown(f"- [{s.get('name', '?')}]({s.get('url', '#')}) — {s.get('captured_at', '')[:16].replace('T', ' ')} UTC")
                        if s.get("snippet"):
                            st.caption(f"> {s['snippet'][:200]}…")

                st.caption(f"Detected: {detected} UTC | Event ID: {event['event_id']}")

elif page == "Watchlist":
    st.title("👁️ Developing Situations Watchlist")
    st.caption("Events currently in 'developing' or 'peaking' status")

    events = load_events(min_tier="Low", limit=200)
    watchlist = [e for e in events if e.get("status") in ("developing", "peaking")]

    if tier_filter:
        watchlist = [e for e in watchlist if e.get("tier") in tier_filter]

    if not watchlist:
        st.info("No developing situations currently tracked.")
    else:
        for event in watchlist:
            tier = event.get("tier", "?")
            emoji = TIER_EMOJI.get(tier, "❔")
            score = event.get("composite_relevance", 0)
            status = event.get("status", "new")
            num_sources = len(event.get("sources", []))

            st.markdown(
                f"**{emoji} {event.get('headline', '')}**  \n"
                f"Score: **{score:.0f}/100** | Tier: **{tier}** | Status: `{status.upper()}` | Sources: {num_sources}  \n"
                f"Commodities: {', '.join(event.get('commodities_affected', []))}  \n"
                f"_{event.get('summary', '')}_"
            )
            st.markdown("---")

elif page == "Event Archive":
    st.title("📚 Event Archive")

    col1, col2 = st.columns(2)
    search_text = col1.text_input("Search headlines / summaries")
    sort_by = col2.selectbox("Sort by", ["Score (highest)", "Date (newest)", "Date (oldest)"])

    events = load_events(min_tier="Low", limit=500)

    if tier_filter:
        events = [e for e in events if e.get("tier") in tier_filter]
    if commodity_filter:
        events = [e for e in events if commodity_filter.lower() in json.dumps(e.get("commodities_affected", [])).lower()]
    if region_filter:
        events = [e for e in events if region_filter.lower() in json.dumps(e.get("regions", [])).lower()]
    if search_text:
        events = [e for e in events if search_text.lower() in (e.get("headline", "") + e.get("summary", "")).lower()]

    if sort_by == "Score (highest)":
        events.sort(key=lambda x: x.get("composite_relevance", 0), reverse=True)
    elif sort_by == "Date (newest)":
        events.sort(key=lambda x: x.get("detected_at", ""), reverse=True)
    else:
        events.sort(key=lambda x: x.get("detected_at", ""))

    if not events:
        st.info("No events found. Run the pipeline first.")
    else:
        # Summary table
        rows = []
        for e in events:
            rows.append({
                "Tier": f"{TIER_EMOJI.get(e.get('tier','?'), '?')} {e.get('tier','?')}",
                "Score": round(e.get("composite_relevance", 0)),
                "Headline": e.get("headline", "")[:80],
                "Commodities": ", ".join(e.get("commodities_affected", []))[:40],
                "Direction": DIR_EMOJI.get(e.get("expected_direction"), "⚖️"),
                "Status": e.get("status", "?").upper(),
                "Detected": e.get("detected_at", "")[:16].replace("T", " "),
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, height=400)

elif page == "Source Health":
    st.title("📡 Source Health Monitor")

    store = get_store()
    health = store.get_source_health()

    if not health:
        st.info("No source health data yet. Run the pipeline at least once.")
    else:
        for s in health:
            status = s.get("status", "unknown")
            icon = "✅" if status == "ok" else "❌" if status == "error" else "⚪"
            last_checked = (s.get("last_checked") or "never")[:16].replace("T", " ")
            last_success = (s.get("last_success") or "never")[:16].replace("T", " ")

            st.markdown(
                f"{icon} **{s['source_name']}** — "
                f"Last checked: {last_checked} UTC | "
                f"Last success: {last_success} UTC"
                + (f" | Error: _{s['error_message']}_" if s.get("error_message") else "")
            )
