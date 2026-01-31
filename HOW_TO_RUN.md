# How to Run - Listing Intelligence Platform

> **Last Updated**: 2026-01-19

This guide covers complete setup from scratch on Windows using **CMD** (Command Prompt).

> **Note**: CMD is recommended over PowerShell for this project due to simpler syntax.

---

## Prerequisites

### 1. Python 3.11+

**Check if installed:**
```cmd
python --version
```

**If not installed:**
1. Download from https://www.python.org/downloads/
2. During installation, **check "Add Python to PATH"**
3. Restart your terminal after installation

### 2. Docker Desktop

**Check if installed:**
```cmd
docker --version
docker-compose --version
```

**If not installed:**
1. Download from https://www.docker.com/products/docker-desktop/
2. Install and restart your computer
3. Start Docker Desktop application
4. Wait for Docker to fully start (system tray icon shows "Docker Desktop is running")

### 3. Git (Optional but recommended)

**Check if installed:**
```cmd
git --version
```

**If not installed:**
Download from https://git-scm.com/download/win

---

## Project Setup

### Step 1: Navigate to Project Directory

```cmd
cd C:\Users\Burak\Projects\CascadeProjects\listing-intelligence-platform
```

### Step 2: Create Environment File

```cmd
copy .env.example .env
```

### Step 3: Install uv (Fast Python Package Manager)

```cmd
pip install uv
```

### Step 4: Create and Activate Virtual Environment

```cmd
uv venv
.venv\Scripts\activate
```

You should see `(.venv)` prefix in your terminal prompt.

> **Alternative (without uv):**
> ```cmd
> python -m venv .venv
> .venv\Scripts\activate
> ```

### Step 5: Install Dependencies

```cmd
uv pip install -e ".[dev]"
```

> **Alternative (without uv):**
> ```cmd
> pip install -e ".[dev]"
> ```

### Step 6: Start PostgreSQL Database (Fresh Start)

**IMPORTANT: If this is your first time OR you have database auth issues:**
```cmd
docker-compose down -v
docker-compose up -d
```

The `-v` flag removes existing volumes (resets database with correct credentials).

Verify it's running:
```cmd
docker-compose ps
```

Expected output:
```
NAME           IMAGE                COMMAND                  STATUS
cmi-postgres   postgres:16-alpine   "docker-entrypoint.s…"   Up (healthy)
```

### Step 7: Initialize Database

```cmd
cmi init-db
```

Expected output:
```
Initializing database...
✓ Database connection successful
Found 3 migration(s)
  Applying: 001_create_raw_schema.sql
  Applying: 002_create_ingestion_runs.sql
  Applying: 003_create_raw_events.sql
✓ Database initialized successfully
✓ Schema 'raw' verified
  ✓ Table: raw.ingestion_runs
  ✓ Table: raw.raw_events
```

---

## Running the Application

### Run Demo Ingestion

```cmd
cmi ingest demo
```

### List Ingestion Runs

```cmd
cmi list-runs
```

### Check System Status

```cmd
cmi status
```

### List Filter Profiles

```cmd
cmi ingest list-profiles
```

### Run Housing Ingestion (with profile)

```cmd
cmi ingest housing --profile demo --dry-run
```

### Run Tests

```cmd
pytest -v
```

### Run Tests with Coverage

```cmd
pytest --cov=cmi --cov-report=html
```

---

## Common Commands

### Ingestion Commands
| Command | Description |
|---------|-------------|
| `cmi ingest demo` | Synthetic data (3 listings, no network) |
| `cmi ingest dataset --path <file> --limit 10` | Ingest from local JSON/CSV |
| `cmi ingest housing -p small` | Live scraping (⚠️ may return 403) |
| `cmi ingest list-profiles` | List available filter profiles |

### Query Commands
| Command | Description |
|---------|-------------|
| `cmi query market-summary` | District-level price statistics |
| `cmi query listings --district Kadıköy` | Filter individual listings |
| `cmi query runs` | Recent ingestion run history |
| `cmi query price-distribution` | Price histogram |

### Quality & AI Commands
| Command | Description |
|---------|-------------|
| `cmi quality report` | Data quality metrics for latest run |
| `cmi quality reliability` | Source reliability summary |
| `cmi ai market-report` | AI market analysis (mock LLM) |
| `cmi ai quality-report` | AI quality assessment (mock LLM) |

### Experiment Commands
| Command | Description |
|---------|-------------|
| `cmi experiments list` | List tracked experiment runs |
| `cmi experiments run --mode dataset --limit 10` | Run logged experiment |
| `cmi experiments reports` | List experiment report files |

### InsideAirbnb Commands (NEW)
| Command | Description |
|---------|-------------|
| `cmi ingest insideairbnb load --city amsterdam --snapshot 2024-09-14 --path <file>` | Load listings CSV |
| `cmi ingest insideairbnb list-sources` | List registered source files |

### System Commands
| Command | Description |
|---------|-------------|
| `cmi init-db` | Initialize database schema |
| `cmi status` | Show system status |
| `cmi list-runs` | List recent ingestion runs |
| `cmi --help` | Show all available commands |

---

## Stopping and Restarting

### Stop PostgreSQL
```cmd
docker-compose down
```

### Stop PostgreSQL and Delete Data (Reset Database)
```cmd
docker-compose down -v
```

### Restart PostgreSQL
```cmd
docker-compose up -d
```

### Deactivate Virtual Environment
```cmd
deactivate
```

---

## Troubleshooting

### "cmi is not recognized"

The package isn't installed. Make sure you:
1. Activated the virtual environment (`.venv\Scripts\activate`)
2. Installed the package (`pip install -e ".[dev]"`)

### "docker-compose is not recognized"

Docker Desktop isn't installed or not in PATH. Install Docker Desktop and restart your terminal.

### Database Connection Failed / Password Authentication Failed

The database volume has old credentials. Reset it:
```cmd
docker-compose down -v
docker-compose up -d
```

Then wait a few seconds and try again.

### Port 5433 Already in Use

If port 5433 is also occupied:
1. Stop the other instance, or
2. Change port in `.env` to another free port:
   ```
   POSTGRES_PORT=5434
   ```

> **Note**: This project defaults to port 5433 (not 5432) to avoid conflicts 
> with existing PostgreSQL installations. See ADR-013 in memory_bank.

---

## Development Workflow

### Daily Startup
```cmd
cd C:\Users\Burak\Projects\CascadeProjects\listing-intelligence-platform
.venv\Scripts\activate
docker-compose up -d
cmi status
```

### Before Committing
```cmd
ruff check .
pytest -v
```

### End of Day
```cmd
docker-compose down
deactivate
```

---

## Installing Optional Dependencies

### For Web Scraping (Phase 1+)
```cmd
uv pip install -e ".[scraping]"
```

### For Reporting (Phase 2+)
```cmd
uv pip install -e ".[reporting]"
```

### All Optional Dependencies
```cmd
uv pip install -e ".[dev,scraping,reporting]"
```

---

## File Locations

| Path | Description |
|------|-------------|
| `.env` | Environment configuration (create from `.env.example`) |
| `cmi/` | Main application code |
| `tests/` | Test suite |
| `docs/` | Project documentation |
| `memory_bank/` | Living documentation |
| `config/` | Configuration files |

---

## Getting Help

1. Check `cmi --help` for CLI options
2. Read `docs/` for project rules and standards
3. Check `memory_bank/` for technical details
4. Run `cmi status` for system diagnostics
