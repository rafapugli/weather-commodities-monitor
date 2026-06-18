# Weather Commodities Monitor

A production-grade pipeline that continuously monitors weather-related sources, extracts market-relevant events, scores their relevance to tradeable commodities, and delivers push email alerts plus a live Streamlit dashboard.

## Commodity coverage
Energy (natural gas, power, crude/refining) · Softs & grains (coffee, cocoa, sugar, OJ, cotton, wheat, corn, soybeans) · Metals & shipping

## Architecture
```
Ingestion → Normalization → LLM Extraction → Scoring → Dedup/Cluster → Storage → Alerts + Dashboard
```

## Setup

### 1. Clone / copy the project
```bash
cd weather-commodities-monitor
```

### 2. Create a virtual environment
```bash
python -m venv .venv
source .venv/bin/activate        # Mac/Linux
.venv\Scripts\activate           # Windows
pip install -r requirements.txt
```

### 3. Configure secrets
```bash
cp .env.example .env
# Edit .env with your API keys and email credentials
```
Required keys are documented in `.env.example`. The minimum to run is:
- `OPENAI_API_KEY` — for event extraction and scoring
- Gmail SMTP credentials — for email alerts

### 4. Run the pipeline once (test)
```bash
python src/main.py --once
```

### 5. Start the scheduler (hourly polling)
```bash
python src/main.py --schedule
```

### 6. Launch the dashboard
```bash
streamlit run dashboard/app.py
# Opens at http://localhost:8501
```

## Configuration
| File | Purpose |
|---|---|
| `config/sources.yaml` | Source registry — which feeds to monitor, access method, reliability tier |
| `config/scoring.yaml` | Relevance scoring weights and alert-tier thresholds |
| `.env` | Secrets and runtime settings (never commit this) |

## Project structure
```
weather-commodities-monitor/
├── README.md
├── PROJECT_LOG.md         # running log of decisions and open questions
├── .env.example           # required env vars (no real secrets)
├── requirements.txt
├── research/
│   ├── literature/        # source PDFs / saved links
│   ├── bibliography.md    # annotated bibliography
│   ├── linkage_map.md     # human-readable weather→commodity map
│   └── linkage_map.json   # machine-readable version (used by pipeline)
├── config/
│   ├── sources.yaml       # source registry
│   └── scoring.yaml       # scoring rubric
├── src/
│   ├── main.py            # entry point (scheduler + one-shot mode)
│   ├── ingestion/         # per-source-type collectors
│   ├── extraction.py      # LLM-based event extraction
│   ├── scoring.py         # relevance scoring
│   ├── dedup.py           # deduplication and event clustering
│   ├── storage.py         # SQLite event store
│   └── alerts.py          # email alert delivery
├── dashboard/
│   └── app.py             # Streamlit dashboard
├── data/
│   ├── events.db          # SQLite database (auto-created)
│   ├── raw/               # raw captured content
│   └── cache/             # HTTP cache to avoid hammering sources
└── tests/
    ├── test_scoring.py
    └── fixtures/          # recorded responses for dry-run / backtest
```

## Alert format
```
🌦️ [CRITICAL] Brazil arabica belt frost — multi-year supply threat
Commodities: Arabica coffee (KC) · Likely direction: Bullish
Region: Minas Gerais / São Paulo · Window: May–Aug frost season · Score: 91/100
Why it matters: Frost in the Southern Hemisphere winter damages/kills coffee trees,
cutting current and future-year supply. 2021 event added ~$1/lb within weeks.
Sources: NOAA CPC, Reuters · Status: DEVELOPING
```

## Scoring tiers
| Score | Tier | Action |
|---|---|---|
| 85–100 | Critical | Immediate email alert |
| 70–84 | High | Email alert |
| 45–69 | Medium | Dashboard only + daily digest |
| 20–44 | Low | Dashboard, low priority |
| <20 | Noise | Logged, not surfaced |

## Testing
```bash
pytest tests/
python src/main.py --backtest   # replay historical fixtures
```
