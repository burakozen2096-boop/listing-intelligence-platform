# How to Run the Listing Intelligence Platform

One-touch workflow to run the complete MVP analysis pipeline.

## Prerequisites

- **Windows 10/11** with CMD.exe (not PowerShell)
- **Docker Desktop** running
- **Python 3.11+** with uv package manager
- **Git** for cloning

## Quick Start (One-Touch)

Open **CMD.exe** (not PowerShell) and run:

```cmd
REM 1. Clone repository
git clone https://github.com/your-username/listing-intelligence-platform.git
cd listing-intelligence-platform

REM 2. Create and activate virtual environment
uv venv
call .venv\Scripts\activate.bat
set PYTHONIOENCODING=utf-8

REM 3. Install dependencies
uv pip install -e ".[dev]"

REM 4. Start PostgreSQL database
docker-compose up -d

REM 5. Initialize database schema
.venv\Scripts\cmi.exe init-db

REM 6. Ingest Amsterdam data (3 snapshots)
.venv\Scripts\cmi.exe ingest insideairbnb sync --city amsterdam --snapshot 2023-12-12
.venv\Scripts\cmi.exe ingest insideairbnb sync --city amsterdam --snapshot 2024-03-11
.venv\Scripts\cmi.exe ingest insideairbnb sync --city amsterdam --snapshot 2024-06-10

REM 7. Run dbt transformations
cd dbt_project
..\.venv\Scripts\dbt.exe run
..\.venv\Scripts\dbt.exe test
cd ..

REM 8. Generate analysis (10 charts + report)
.venv\Scripts\python.exe scripts\mvp_analysis.py

REM 9. View results
start reports\analysis\AMSTERDAM_MVP_REPORT.md
```

## Output Files

After running the pipeline:

```
reports/analysis/
├── AMSTERDAM_MVP_REPORT.md    # Full analysis report
└── charts/
    ├── 01_summary_market_overview.png
    ├── 02_summary_churn_retention.png
    ├── 03_summary_price_distribution.png
    ├── 04_summary_neighborhood_growth.png
    ├── 05_summary_neighborhood_price.png
    ├── 06_detailed_availability_tiers.png
    ├── 07_detailed_minimum_nights.png
    ├── 08_detailed_review_quality.png
    ├── 09_detailed_host_professionalization.png
    └── 10_combined_consistency.png
```

## Verification Commands

```cmd
REM Check CLI is working
.venv\Scripts\cmi.exe --help

REM Check database connection
.venv\Scripts\cmi.exe status

REM View ingestion runs
.venv\Scripts\cmi.exe query runs

REM Check dbt models
cd dbt_project
..\.venv\Scripts\dbt.exe ls
cd ..
```

## Troubleshooting

### PowerShell Execution Policy Error
**Solution:** Use CMD.exe instead of PowerShell

### Database Connection Refused
```cmd
REM Check Docker is running
docker ps

REM Restart PostgreSQL
docker-compose down
docker-compose up -d
```

### Unicode/Encoding Errors
```cmd
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
```

### dbt Profile Not Found
Create `%USERPROFILE%\.dbt\profiles.yml`:
```yaml
cmi:
  target: dev
  outputs:
    dev:
      type: postgres
      host: localhost
      port: 5433
      user: cmi
      password: cmi_dev_password
      dbname: cmi
      schema: staging
```

## Data Sources

- **InsideAirbnb:** Public Airbnb listings data (CC0 license)
- **City:** Amsterdam
- **Snapshots:** Dec 2023, Mar 2024, Jun 2024
- **Datasets:** listings_summary (~16 cols) + listings_detailed (~75 cols)

No scraping is performed - data is downloaded from InsideAirbnb's public archive.
