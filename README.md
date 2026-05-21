# YouTube Analytics Pipeline

A production-grade data pipeline and analytics dashboard built on public YouTube data.
Designed to give YouTube creators a clear, automated view of their channel performance — every morning, no spreadsheets.

**Test channel:** Raj Shamani (@rajshamani) — 17.5M subscribers, 2,476 videos

---

## What it does

- Fetches the full video catalogue and channel stats daily via the YouTube Data API v3
- Loads raw data into PostgreSQL with full idempotency — safe to re-run anytime
- Transforms data through a tested dbt pipeline (Bronze → Silver → Gold)
- Serves a Metabase dashboard with actionable creator insights

---

## Key findings on Raj Shamani's channel

- Shorts drive **44% higher engagement** than Long Form content (4.89% vs 3.4%)
- Channel views peaked in **2023 at 901.8M** and have slightly declined since
- Top video: Khan Sir on India vs China, Pakistan — **40M+ views**
- Category 22 (People & Blogs) dominates with **1.9B total views**

---

## Architecture

```
YouTube Data API v3
        ↓
Python ingestion (main.py)
  ├── start_pipeline_run()
  ├── upsert_videos()          — 2,476 videos, paginated
  ├── upsert_channel_stats()   — daily channel snapshot
  └── finish_pipeline_run()
        ↓
PostgreSQL — raw schema (Bronze)
  ├── raw.pipeline_runs        — observability logbook
  ├── raw.raw_videos           — daily video snapshots
  └── raw.raw_channel_stats    — daily channel metrics
        ↓
dbt — staging schema (Silver)
  ├── stg_videos               — cast types, parse duration, clean nulls
  └── stg_channel_stats        — cast types, rename columns
        ↓
dbt — intermediate schema
  └── int_video_metrics        — engagement_rate, video_type, age_days
        ↓
dbt — marts schema (Gold)
  ├── mart_video_performance   — latest snapshot per video, dashboard-ready
  └── mart_channel_growth      — daily subscriber + view trends
        ↓
Metabase Dashboard
```

---

## Stack

| Layer | Tool |
|---|---|
| Ingestion | Python 3.10, requests, psycopg2 |
| Storage | PostgreSQL 16 |
| Transformation | dbt-postgres 1.8 |
| Visualisation | Metabase |
| Infrastructure | Docker, Terraform (coming soon) |

---

## Production patterns used

**Idempotency** — every table uses `ON CONFLICT (...) DO UPDATE`. Re-running the pipeline for the same date refreshes numbers, never creates duplicates.

**Observability** — `raw.pipeline_runs` tracks every run with start time, end time, status, row count, and error messages. Every Bronze row is stamped with a `pipeline_run_id`.

**Medallion architecture** — Bronze (raw API dumps) → Silver (cleaned + typed) → Gold (aggregated, dashboard-ready). Each layer owned by the right tool.

**dbt testing** — `not_null` and composite uniqueness tests on every staging model. Pipeline fails loudly on bad data before it reaches the dashboard.

**Source freshness** — dbt warns if Bronze tables haven't been updated in 24 hours.

**Data lineage** — full lineage graph from `raw.raw_videos` to `mart_video_performance` visible in `dbt docs`.

---

## Setup

### Prerequisites
- Python 3.10+
- PostgreSQL 16+
- Java 11+ (for Metabase)
- YouTube Data API v3 key ([get one here](https://console.cloud.google.com))

### 1. Clone and install
```bash
git clone https://github.com/WhiteW00lf/yt-pipeline
cd yt-pipeline
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Fill in your values
```

Required variables:
```
DB_NAME=youtube
DB_USER=your_postgres_user
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
APP_KEY=your_youtube_api_key
PLAYLIST_ID=your_channel_uploads_playlist_id
```

### 3. Create the database
```bash
createdb youtube
psql youtube -f create_tables.sql
```

### 4. Run the pipeline
```bash
python ingestion.py
```

### 5. Run dbt transforms
```bash
cd youtube_pipeline
dbt deps
dbt run
dbt test
```

### 6. View docs and lineage
```bash
dbt docs generate
dbt docs serve
```

### 7. Launch Metabase
```bash
java -jar metabase.jar
# Open http://localhost:3000
# Connect to PostgreSQL, point at the marts schema
```



## Verification queries

```sql
-- Pipeline health
SELECT run_date, status, rows_loaded, finished_at
FROM raw.pipeline_runs
ORDER BY started_at DESC LIMIT 5;

-- Data freshness
SELECT COUNT(*), snapshot_date
FROM raw.raw_videos
GROUP BY snapshot_date
ORDER BY snapshot_date DESC;

-- Top 10 videos
SELECT title, view_count, engagement_rate, video_type
FROM marts.mart_video_performance
ORDER BY view_count DESC LIMIT 10;

-- Channel growth
SELECT snapshot_date, subscriber_count, subscriber_growth
FROM marts.mart_channel_growth
ORDER BY snapshot_date DESC;
```

---

## Roadmap

- [ ] Docker — containerize ingestion + dbt
- [ ] Terraform — provision cloud PostgreSQL + compute
- [ ] Backfill script — historical data via batch API calls
- [ ] Slack alerts — notify on pipeline failure
- [ ] Multi-channel support — one pipeline, any creator

---

## About

Built as a freelance data engineering portfolio project.
Demonstrates end-to-end pipeline design, production patterns, and creator analytics.

Open to data engineering and analytics projects — [connect on LinkedIn](  https://www.linkedin.com/in/surya-poojary-a6979229)