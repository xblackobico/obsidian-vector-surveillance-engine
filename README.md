# Obsidian Vector — Surveillance Engine

<div align="center">
  <img src="assets/logo/obsidian_vector_logo_header.png" alt="Obsidian Vector" width="380" />
</div>

Institutional-style AI market intelligence platform for screening, ranking, and researching global technology and AI equities with a polished Streamlit dashboard and a local-first Python backend.

## Highlights
- Global universe modes including **global_emerging**, **global_developed**, and **global_max**
- Country, region, development-class, sector, and exchange filtering
- Multi-factor scoring: valuation, growth, momentum, quality, policy, and risk
- Forecast, alerts, research workspace, and sector intelligence pages
- Branded, dark-theme dashboard with professional card layout and proper logo integration
- Git-ready repository with launch scripts, tests, and environment template

## Repository Layout
```
assets/logo/                Brand assets
dashboard/                  Streamlit application and pages
data_pipeline/              Universe build, ingestion, and pipeline logic
analytics_engine/           Indicator generation
scoring_engine/             Opportunity scoring
forecast_engine/            Forecast logic
policy_engine/              Policy / macro signal logic
alerts_engine/              Alert generation and review queue
insight_engine/             Research notes and narrative support
scheduler/                  Autonomous run controller
database/                   SQLite database layer
docs/                       Obsidian_vector_system_documentation
configs/                    Runtime settings and country mappings
run_pipeline.py             One-shot pipeline runner
run_dashboard.py            Dashboard launcher
launch_system.py            Run pipeline, then launch dashboard
```

## Quick Start
1. Create and activate a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy the example environment file if desired:
   ```bash
   cp .env.example .env
   ```
4. Initialize and run the pipeline:
   ```bash
   python run_pipeline.py
   ```
5. Launch the dashboard:
   ```bash
   python run_dashboard.py
   ```

Or run the full local workflow:
```bash
python launch_system.py
```

## Recommended Large-Universe Settings
```bash
OV_UNIVERSE_MODE=global_max
OV_MAX_TICKERS=25000
OV_PRICE_BATCH_SIZE=150
OV_FUNDAMENTAL_LIMIT=400
OV_METADATA_LIMIT=1200
```

## Git Ready
This repository already includes:
- `.gitignore`
- `.env.example`
- root launch scripts
- smoke tests
- normalized logo assets

Push to GitHub:
```bash
git init
git add .
git commit -m "Polished Obsidian Vector build"
git branch -M main
git remote add origin <YOUR_REPO_URL>
git push -u origin main
```

## Notes
- Free data-source coverage is best-effort and metadata depth varies by symbol.
- SQLite is the MVP database; PostgreSQL can be added later for hosted multi-user deployment.

## Migration Deliverable 1
This repository now includes the **first migration deliverable** for moving from Streamlit to a product-grade frontend while preserving the existing Python backend and SQLite database.

### New Additions
- `api/` — FastAPI layer exposing overview, screener, stock detail, alerts, and sector endpoints.
- `frontend/` — React + Tailwind + Plotly frontend scaffold aligned to the premium mockup direction.
- `run_api.py` — launch the API locally.
- `launch_migration.py` — one-command starter for API + frontend (requires Node.js).

### Run the migration prototype
1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   cd ..
   ```
3. Start the migrated app stack:
   ```bash
   python launch_migration.py
   ```

### Manual start
Backend API:
```bash
python run_api.py
```
Frontend:
```bash
cd frontend
npm run dev
```
