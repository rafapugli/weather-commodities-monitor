# Weather Commodities Monitor — Project Log

## Session 1 — 2026-06-11

### Scope confirmation (user answers)

| Question | Answer |
|---|---|
| Commodity priorities | All: energy (nat gas, power, crude/refining) + softs/grains (coffee, cocoa, sugar, OJ, cotton, wheat, corn, soybeans) + metals/shipping |
| Trading horizon & latency | Swing (days–weeks); hourly alert refresh |
| Communication channel | Email (rafapugli@gmail.com) |
| Data budget | Free & open sources only |
| Runtime & hosting | Local machine |
| Tech stack | Python + SQLite + Streamlit (defaults) |

### Assumptions logged
- Alert email: rafapugli@gmail.com (confirm if different recipient wanted)
- SMTP: Gmail SMTP with app password; configurable in `.env`
- Dashboard port: 8501 (Streamlit default)
- Schedule: hourly via APScheduler
- LLM for extraction: OpenAI GPT-4o via API key in `.env`; pipeline stubs gracefully if absent

### Open questions
- [ ] Confirm alert recipient email (assumed rafapugli@gmail.com)
- [ ] Any commodities to exclude or deprioritize?

---

## Phase 1 — Literature review
**Status:** IN PROGRESS

### Plan
Search institutional and peer-reviewed sources covering:
- Supply shocks: drought, frost, flooding, hurricanes, monsoon anomalies
- Demand weather: HDD/CDD, cold snaps, heat domes → gas/power
- Climate oscillations: ENSO (El Niño/La Niña), IOD, NAO, teleconnections
- Phenology/timing windows (planting, flowering, harvest)
- Infrastructure/logistics: Gulf storms, river water levels (Mississippi, Rhine, Panama)
- Lead/lag dynamics and price-discovery

Sources: USDA/WASDE, NOAA/CPC, CME/ICE research, IMF/World Bank commodity papers,
NBER working papers, agricultural and energy economics journals.

### Deliverables
- `research/bibliography.md` — annotated bibliography with verified URLs
- `research/linkage_map.json` + `.md` — structured weather→commodity map

---

## Phase 2 — Linkage map
**Status:** PENDING

---

## Phase 3 — Source registry
**Status:** PENDING

---

## Phase 4 — Scoring methodology
**Status:** PENDING

---

## Phase 5 — Pipeline implementation
**Status:** COMPLETE

### Files delivered
- `src/storage.py` — SQLite event store with WAL mode; events, raw_captures, source_health, alert_log tables
- `src/extraction.py` — OpenAI GPT-4o extraction with linkage_map injected as context; structured JSON output
- `src/scoring.py` — 7-factor weighted scoring (0–100) with override rules for known high-impact templates
- `src/dedup.py` — Event clustering by type+region+commodity within configurable window; lifecycle state machine
- `src/alerts.py` — HTML + text email alerts via Gmail SMTP; single-event and daily digest formats
- `src/ingestion/rss_collector.py` — feedparser-based RSS ingestion with seen-item dedup
- `src/ingestion/html_collector.py` — polite HTML scraper with rate limiting per domain
- `src/ingestion/api_collector.py` — Open-Meteo, NOAA Drought Monitor, NHC RSS collectors
- `src/main.py` — CLI entry point: --once, --schedule, --backtest, --digest, --dry-run
- `dashboard/app.py` — Streamlit dashboard: live feed, watchlist, archive, source health
- `tests/test_scoring.py` — 7 golden test cases covering all key scenarios
- `tests/fixtures/` — 3 recorded real-world events for backtest
- `setup.bat` — Windows quick-start script

### Gate 3: before sending first live alert
Enable sources in `config/sources.yaml` (set `enabled: true`) and confirm with user before running `--schedule`.

---

## Open items (confirm with user)
- [ ] Confirm alert email recipient (currently rafapugli@gmail.com)
- [ ] User to add OPENAI_API_KEY and Gmail app password to `.env`
- [ ] User to review and approve `config/sources.yaml` (Gate 2 checkpoint)
- [ ] Run `pytest tests/` and review backtest output before enabling scheduler
