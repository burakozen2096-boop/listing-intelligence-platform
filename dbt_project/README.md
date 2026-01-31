# CMI Analytics - dbt Project

This dbt project transforms raw scraped data into analytics-ready models.

## Project Structure

```
dbt_project/
├── models/
│   ├── sources.yml          # Raw layer source definitions
│   ├── staging/              # Parsed and cleaned data
│   │   ├── stg_raw_events.sql
│   │   ├── stg_ingestion_runs.sql
│   │   └── schema.yml
│   └── marts/                # Business-ready models
│       ├── dim_listings.sql
│       ├── fct_listing_snapshots.sql
│       ├── fct_daily_market_summary.sql
│       └── schema.yml
├── snapshots/                # SCD Type 2 tracking
│   └── snap_listings.sql
├── macros/                   # Reusable SQL functions
├── tests/                    # Data quality tests
├── seeds/                    # Static reference data
└── analyses/                 # Ad-hoc queries
```

## Setup

### 1. Install dbt

```cmd
uv pip install -e ".[dbt]"
```

### 2. Configure Profile

Option A: Set environment variable to use project profiles.yml:
```cmd
set DBT_PROFILES_DIR=C:\Users\Burak\Projects\CascadeProjects\listing-intelligence-platform\dbt_project
```

Option B: Copy profiles.yml to ~/.dbt/:
```cmd
copy profiles.yml %USERPROFILE%\.dbt\profiles.yml
```

### 3. Verify Connection

```cmd
cd dbt_project
dbt debug
```

## Running dbt

### Run all models
```cmd
dbt run
```

### Run specific model
```cmd
dbt run --select stg_raw_events
```

### Run staging only
```cmd
dbt run --select staging.*
```

### Run tests
```cmd
dbt test
```

### Build snapshots
```cmd
dbt snapshot
```

### Generate documentation
```cmd
dbt docs generate
dbt docs serve
```

## Model Layers

### Staging (`staging` schema)
- **stg_raw_events**: Parsed JSONB payload into typed columns
- **stg_ingestion_runs**: Run metadata with derived metrics

### Marts (`marts` schema)
- **dim_listings**: Current state of each listing
- **fct_listing_snapshots**: Point-in-time listing values per run
- **fct_daily_market_summary**: Daily aggregated market metrics

### Snapshots (`snapshots` schema)
- **snap_listings**: SCD Type 2 tracking of listing changes

## Data Flow

```
raw.raw_events ──► stg_raw_events ──► dim_listings
                                  ├──► fct_listing_snapshots
                                  └──► fct_daily_market_summary

raw.ingestion_runs ──► stg_ingestion_runs ──► (joins with facts)
```

## Tests

- **Source tests**: Validate raw data integrity
- **Model tests**: Ensure transformation correctness
- **Custom tests**: Business-specific validations

Run all tests:
```cmd
dbt test
```

## Macros

- `generate_schema_name`: Custom schema naming (no prefix)
- `format_price`: Currency formatting helper
- `price_bucket`: Price range categorization
