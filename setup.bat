@echo off
REM Quick setup for Weather Commodities Monitor on Windows
REM Run from the weather-commodities-monitor directory

echo === Weather Commodities Monitor Setup ===

REM Create virtual environment
python -m venv .venv
call .venv\Scripts\activate

REM Install dependencies
pip install -r requirements.txt

REM Create .env from template
if not exist .env (
    copy .env.example .env
    echo.
    echo Created .env — EDIT IT NOW and add your API keys before running the pipeline.
    echo Required: OPENAI_API_KEY, ALERT_EMAIL_FROM, ALERT_EMAIL_PASSWORD
) else (
    echo .env already exists — skipping
)

REM Create data directories
mkdir data\raw 2>nul
mkdir data\cache 2>nul

echo.
echo === Setup complete! ===
echo.
echo Next steps:
echo   1. Edit .env with your API keys and email credentials
echo   2. Edit config\sources.yaml — set enabled: true for the sources you want
echo   3. Run the pipeline once:  python src\main.py --once
echo   4. Launch the dashboard:   streamlit run dashboard\app.py
echo   5. Run tests:              pytest tests\
echo   6. Start scheduler:        python src\main.py --schedule
echo.
