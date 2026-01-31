"""Command-line interface for the Listing Intelligence Platform."""

import logging
from pathlib import Path

import click

from cmi.ai.agent import InsightAgent
from cmi.config import get_settings
from cmi.db.connect import get_connection_context, test_connection
from cmi.experiments.randomizer import ProfileRandomizer
from cmi.experiments.registry import ExperimentRegistry
from cmi.ingest.base import run_demo_ingestion
from cmi.ingest.dataset import run_dataset_ingestion
from cmi.ingest.profiles import list_filter_profiles, load_filter_profile
from cmi.quality.monitor import DataQualityMonitor
from cmi.query.engine import QueryEngine
from cmi.utils.logging import setup_logging

logger = logging.getLogger(__name__)


@click.group()
@click.option("--debug", is_flag=True, help="Enable debug logging")
@click.pass_context
def cli(ctx: click.Context, debug: bool) -> None:
    """CMI - Listing Intelligence Platform CLI.

    A portfolio-grade data engineering system for classified listings.
    """
    ctx.ensure_object(dict)
    log_level = "DEBUG" if debug else get_settings().log_level
    setup_logging(level=log_level)


@cli.command("init-db")
def init_db() -> None:
    """Initialize the database schema.

    Creates the raw schema and required tables:
    - raw.ingestion_runs
    - raw.raw_events
    """
    click.echo("Initializing database...")

    # Test connection first
    if not test_connection():
        click.echo("❌ Failed to connect to database. Is PostgreSQL running?", err=True)
        raise click.Abort()

    click.echo("✓ Database connection successful")

    # Get migrations directory
    settings = get_settings()
    migrations_dir = settings.migrations_dir

    if not migrations_dir.exists():
        click.echo(f"❌ Migrations directory not found: {migrations_dir}", err=True)
        raise click.Abort()

    # Get all SQL migration files
    migration_files = sorted(migrations_dir.glob("*.sql"))

    if not migration_files:
        click.echo("❌ No migration files found", err=True)
        raise click.Abort()

    click.echo(f"Found {len(migration_files)} migration(s)")

    # Apply migrations
    with get_connection_context() as conn:
        with conn.cursor() as cur:
            for migration_file in migration_files:
                click.echo(f"  Applying: {migration_file.name}")
                sql = migration_file.read_text(encoding="utf-8")
                try:
                    cur.execute(sql)
                except Exception as e:
                    click.echo(f"❌ Migration failed: {e}", err=True)
                    conn.rollback()
                    raise click.Abort()

        conn.commit()

    click.echo("✓ Database initialized successfully")

    # Verify schema exists
    with get_connection_context() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name = 'raw'"
            )
            if cur.fetchone()[0] == 1:
                click.echo("✓ Schema 'raw' verified")

            cur.execute(
                """
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'raw' ORDER BY table_name
                """
            )
            tables = [row[0] for row in cur.fetchall()]
            for table in tables:
                click.echo(f"  ✓ Table: raw.{table}")


@cli.group("ingest")
def ingest() -> None:
    """Ingestion commands."""
    pass


@ingest.command("demo")
def ingest_demo() -> None:
    """Run demo ingestion with synthetic data.

    Inserts 3 synthetic housing listings for testing.
    """
    click.echo("Running demo ingestion...")

    try:
        result = run_demo_ingestion()
        click.echo("✓ Demo ingestion completed")
        click.echo(f"  Run ID: {result['run_id']}")
        click.echo(f"  Events: {result['event_count']}")
        click.echo(f"  Domain: {result['domain']}")
        click.echo(f"  Entity: {result['entity_type']}")
    except Exception as e:
        click.echo(f"❌ Ingestion failed: {e}", err=True)
        logger.exception("Demo ingestion failed")
        raise click.Abort()


@ingest.command("housing")
@click.option(
    "--profile", "-p",
    default=None,
    help="Filter profile to use (small, medium, full). Default: small"
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be done without actually scraping"
)
def ingest_housing(profile: str | None, dry_run: bool) -> None:
    """Run housing ingestion from sahibinden.com.

    Scrapes Istanbul sale housing listings based on the selected profile.
    """
    # Determine profile
    profile_name = profile or "small"
    filter_profile = load_filter_profile(profile_name)

    if filter_profile is None:
        click.echo(f"❌ Profile not found: {profile_name}", err=True)
        click.echo(f"Available profiles: {', '.join(list_filter_profiles())}")
        raise click.Abort()

    click.echo(f"Profile: {filter_profile.name}")
    click.echo(f"  Description: {filter_profile.description}")
    click.echo(f"  Domain: {filter_profile.domain}")
    click.echo(f"  Max pages: {filter_profile.settings.max_pages or 'unlimited'}")
    click.echo(f"  Max listings: {filter_profile.settings.max_listings or 'unlimited'}")

    if dry_run:
        click.echo("\n[DRY RUN] No actual scraping performed.")
        return

    # Check if synthetic
    if filter_profile.synthetic:
        click.echo("\nSynthetic profile - running demo ingestion...")
        result = run_demo_ingestion()
    else:
        click.echo("\nStarting housing scraper...")
        try:
            from cmi.ingest.housing.scraper import run_housing_scraper
            result = run_housing_scraper(profile_name)
        except ImportError as e:
            click.echo(f"❌ Scraping dependencies not installed: {e}", err=True)
            click.echo("Run: pip install -e \".[scraping]\"")
            raise click.Abort()

    click.echo("\n✓ Ingestion completed")
    click.echo(f"  Run ID: {result['run_id']}")
    click.echo(f"  Events: {result['event_count']}")
    click.echo(f"  Status: {result['status']}")

    if result.get("http_stats"):
        stats = result["http_stats"]
        click.echo(f"  HTTP requests: {stats.get('requests', 0)}")
        click.echo(f"  Cache hits: {stats.get('cache_hits', 0)}")

    if result.get("errors"):
        click.echo(f"  Errors: {len(result['errors'])}")


@ingest.command("dataset")
@click.option("--path", "-f", required=True, type=click.Path(exists=True), help="Path to JSON or CSV dataset file")
@click.option("--domain", "-d", default="dataset", help="Domain name for this ingestion")
@click.option("--entity-type", "-e", default="housing_sale", help="Entity type")
@click.option("--limit", "-l", type=int, default=None, help="Maximum records to ingest")
def ingest_dataset(path: str, domain: str, entity_type: str, limit: int | None) -> None:
    """Ingest data from a local JSON or CSV file.
    
    This provides a compliant data path for testing and development
    without requiring live network access.
    
    Example:
        cmi ingest dataset --path tests/fixtures/housing_sample.json --limit 10
    """
    click.echo(f"Ingesting from dataset: {path}")
    click.echo(f"  Domain: {domain}")
    click.echo(f"  Entity type: {entity_type}")
    if limit:
        click.echo(f"  Limit: {limit}")
    
    try:
        result = run_dataset_ingestion(
            path=path,
            domain=domain,
            entity_type=entity_type,
            limit=limit,
        )
        click.echo("\n✓ Dataset ingestion completed")
        click.echo(f"  Run ID: {result['run_id']}")
        click.echo(f"  Events: {result['event_count']}")
        click.echo(f"  Source: {result['source_file']}")
        
        if result.get("errors"):
            click.echo(f"  Warnings: {len(result['errors'])}")
            
    except FileNotFoundError as e:
        click.echo(f"❌ File not found: {e}", err=True)
        raise click.Abort()
    except Exception as e:
        click.echo(f"❌ Ingestion failed: {e}", err=True)
        logger.exception("Dataset ingestion failed")
        raise click.Abort()


@ingest.group("insideairbnb")
def ingest_insideairbnb() -> None:
    """InsideAirbnb snapshot ingestion commands."""
    pass


@ingest_insideairbnb.command("load")
@click.option("--city", "-c", required=True, help="City name (e.g., amsterdam, london)")
@click.option("--snapshot", "-s", required=True, help="Snapshot date (YYYY-MM-DD)")
@click.option("--path", "-p", required=True, type=click.Path(exists=True), help="Path to listings CSV")
@click.option("--limit", "-l", type=int, default=None, help="Max rows to load (for testing)")
def insideairbnb_load(city: str, snapshot: str, path: str, limit: int | None) -> None:
    """Load InsideAirbnb listings CSV into raw schema.
    
    Example:
        cmi ingest insideairbnb load --city amsterdam --snapshot 2024-09-14 \\
            --path tests/fixtures/insideairbnb/listings_summary_amsterdam_2024-09-14.csv
    """
    from datetime import datetime
    from cmi.ingest.insideairbnb.loader import load_listings_csv
    
    try:
        snapshot_date = datetime.strptime(snapshot, "%Y-%m-%d").date()
    except ValueError:
        click.echo(f"❌ Invalid date format: {snapshot}. Use YYYY-MM-DD.", err=True)
        raise click.Abort()
    
    click.echo(f"Loading InsideAirbnb listings...")
    click.echo(f"  City: {city}")
    click.echo(f"  Snapshot: {snapshot_date}")
    click.echo(f"  File: {path}")
    if limit:
        click.echo(f"  Limit: {limit}")
    
    try:
        result = load_listings_csv(
            path=path,
            city=city,
            snapshot_date=snapshot_date,
            limit=limit,
        )
        click.echo(f"\n✓ Load completed")
        click.echo(f"  Run ID: {result['run_id']}")
        click.echo(f"  Events: {result['event_count']}")
        
        if result.get("errors"):
            click.echo(f"  Warnings: {len(result['errors'])}")
            
    except FileNotFoundError as e:
        click.echo(f"❌ File not found: {e}", err=True)
        raise click.Abort()
    except Exception as e:
        click.echo(f"❌ Load failed: {e}", err=True)
        logger.exception("InsideAirbnb load failed")
        raise click.Abort()


@ingest_insideairbnb.command("list-sources")
@click.option("--city", "-c", default=None, help="Filter by city")
@click.option("--status", "-s", default=None, help="Filter by status")
def insideairbnb_list_sources(city: str | None, status: str | None) -> None:
    """List registered InsideAirbnb source files."""
    from cmi.ingest.insideairbnb.loader import list_source_files
    
    sources = list_source_files(city=city, status=status)
    
    if not sources:
        click.echo("No source files registered.")
        return
    
    click.echo(f"\nRegistered InsideAirbnb Sources ({len(sources)}):")
    click.echo("-" * 80)
    click.echo(f"{'City':<15} {'Type':<12} {'Snapshot':<12} {'Status':<10} {'Rows':<8} {'Loaded'}")
    click.echo("-" * 80)
    
    for src in sources:
        loaded = src['loaded_at'].strftime("%Y-%m-%d %H:%M") if src['loaded_at'] else "-"
        rows = str(src['row_count']) if src['row_count'] else "-"
        click.echo(
            f"{src['city']:<15} {src['dataset_type']:<12} {str(src['snapshot_date']):<12} "
            f"{src['status']:<10} {rows:<8} {loaded}"
        )


@ingest_insideairbnb.command("sync")
@click.option("--city", "-c", required=True, help="City name (e.g., amsterdam)")
@click.option("--snapshot", "-s", required=True, help="Snapshot date (YYYY-MM-DD)")
@click.option("--dataset", "-d", default="listings_summary", 
              help="Dataset type (listings_summary, listings, calendar, reviews)")
@click.option("--force", "-f", is_flag=True, help="Force re-download and re-load")
def insideairbnb_sync(city: str, snapshot: str, dataset: str, force: bool) -> None:
    """Fetch and load an InsideAirbnb snapshot.
    
    Downloads the file from InsideAirbnb (if not cached) and loads into database.
    Files are saved to data/insideairbnb/raw/ (gitignored).
    
    This is idempotent - running again will skip if already loaded.
    
    Example:
        cmi ingest insideairbnb sync --city amsterdam --snapshot 2024-09-14
        cmi ingest insideairbnb sync -c amsterdam -s 2024-06-10 --force
    """
    from cmi.ingest.insideairbnb.loader import fetch_and_load_snapshot
    
    click.echo(f"Syncing InsideAirbnb snapshot...")
    click.echo(f"  City: {city}")
    click.echo(f"  Snapshot: {snapshot}")
    click.echo(f"  Dataset: {dataset}")
    if force:
        click.echo(f"  Force: Yes")
    
    try:
        result = fetch_and_load_snapshot(
            city=city,
            snapshot_date=snapshot,
            dataset_type=dataset,
            force=force,
        )
        
        if result.get("skipped"):
            click.echo(f"\n[SKIP] Already loaded: {result.get('row_count', '?')} rows")
            click.echo(f"  Use --force to re-load")
        else:
            click.echo(f"\n[OK] Sync completed")
            click.echo(f"  File: {result.get('local_path')}")
            click.echo(f"  Size: {result.get('file_size', 0):,} bytes")
            click.echo(f"  Run ID: {result.get('run_id')}")
            click.echo(f"  Events: {result.get('event_count', 0):,}")
            
    except ValueError as e:
        click.echo(f"[ERROR] {e}", err=True)
        raise click.Abort()
    except Exception as e:
        click.echo(f"[ERROR] Sync failed: {e}", err=True)
        logger.exception("InsideAirbnb sync failed")
        raise click.Abort()


@ingest_insideairbnb.command("detect")
@click.option("--city", "-c", default=None, help="Filter by city")
@click.option("--manifest", "-m", default=None, type=click.Path(exists=True), 
              help="Path to manifest YAML (default: config/insideairbnb_manifest.yaml)")
def insideairbnb_detect(city: str | None, manifest: str | None) -> None:
    """Detect new snapshots not yet loaded.
    
    Compares the manifest file against the source_files registry
    to identify snapshots that need to be loaded.
    
    Example:
        cmi ingest insideairbnb detect
        cmi ingest insideairbnb detect --city amsterdam
    """
    from cmi.ingest.insideairbnb.loader import detect_new_snapshots
    
    try:
        result = detect_new_snapshots(manifest_path=manifest, city=city)
    except FileNotFoundError as e:
        click.echo(f"[ERROR] {e}", err=True)
        raise click.Abort()
    except Exception as e:
        click.echo(f"[ERROR] Detection failed: {e}", err=True)
        raise click.Abort()
    
    click.echo(f"\nSnapshot Detection Results")
    click.echo("=" * 60)
    click.echo(f"Total in manifest: {result['total_in_manifest']}")
    click.echo(f"Already loaded:    {result['loaded_count']}")
    click.echo(f"New (not loaded):  {result['new_count']}")
    click.echo("=" * 60)
    
    if result['new_snapshots']:
        click.echo(f"\nNew Snapshots ({result['new_count']}):")
        click.echo("-" * 60)
        click.echo(f"{'City':<15} {'Date':<12} {'Type':<18} {'Fixture'}")
        click.echo("-" * 60)
        for snap in result['new_snapshots']:
            fixture = "[fix]" if snap.get('has_fixture') else ""
            click.echo(
                f"{snap['city']:<15} {snap['snapshot_date']:<12} "
                f"{snap['dataset_type']:<18} {fixture}"
            )
        click.echo("")
        click.echo("To load a snapshot, run:")
        click.echo("  cmi ingest insideairbnb sync --city <city> --snapshot <date>")
    else:
        click.echo("\n[OK] All manifest snapshots are already loaded!")


@ingest.command("list-profiles")
def list_profiles() -> None:
    """List available filter profiles."""
    profiles = list_filter_profiles()

    if not profiles:
        click.echo("No profiles found.")
        return

    click.echo("Available filter profiles:")
    click.echo("-" * 60)

    for name in profiles:
        profile = load_filter_profile(name)
        if profile:
            status = "✓" if profile.enabled else "✗"
            synthetic = " [synthetic]" if profile.synthetic else ""
            click.echo(f"  {status} {name:12} - {profile.description}{synthetic}")


@cli.command("list-runs")
@click.option("--limit", "-n", default=10, help="Number of runs to show")
@click.option("--domain", "-d", default=None, help="Filter by domain")
def list_runs(limit: int, domain: str | None) -> None:
    """List recent ingestion runs."""
    click.echo("Recent ingestion runs:")
    click.echo("-" * 80)

    with get_connection_context() as conn:
        with conn.cursor() as cur:
            query = """
                SELECT run_id, started_at, completed_at, status, 
                       domain, entity_type, filter_profile, event_count
                FROM raw.ingestion_runs
                WHERE (%s IS NULL OR domain = %s)
                ORDER BY started_at DESC
                LIMIT %s
            """
            cur.execute(query, (domain, domain, limit))
            rows = cur.fetchall()

            if not rows:
                click.echo("No runs found.")
                return

            for row in rows:
                run_id, started, completed, status, dom, entity, profile, count = row
                duration = ""
                if completed and started:
                    delta = completed - started
                    duration = f" ({delta.total_seconds():.1f}s)"

                status_icon = "✓" if status == "completed" else "✗" if status == "failed" else "⋯"

                click.echo(
                    f"{status_icon} {run_id[:8]}... | {started.strftime('%Y-%m-%d %H:%M')} | "
                    f"{status:10} | {dom:12} | {entity:15} | {count:4} events{duration}"
                )


@cli.command("status")
def status() -> None:
    """Show system status."""
    click.echo("Listing Intelligence Platform - Status")
    click.echo("=" * 40)

    # Database connection
    click.echo("\nDatabase:")
    if test_connection():
        click.echo("  ✓ Connected")

        with get_connection_context() as conn:
            with conn.cursor() as cur:
                # Check schema
                cur.execute(
                    "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name = 'raw'"
                )
                if cur.fetchone()[0] == 1:
                    click.echo("  ✓ Schema 'raw' exists")
                else:
                    click.echo("  ✗ Schema 'raw' not found (run: cmi init-db)")

                # Count runs
                try:
                    cur.execute("SELECT COUNT(*) FROM raw.ingestion_runs")
                    run_count = cur.fetchone()[0]
                    click.echo(f"  Total runs: {run_count}")
                except Exception:
                    pass

                # Count events
                try:
                    cur.execute("SELECT COUNT(*) FROM raw.raw_events")
                    event_count = cur.fetchone()[0]
                    click.echo(f"  Total events: {event_count}")
                except Exception:
                    pass
    else:
        click.echo("  ✗ Not connected")

    # Configuration
    settings = get_settings()
    click.echo("\nConfiguration:")
    click.echo(f"  Log level: {settings.log_level}")
    click.echo(f"  Database: {settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}")


@cli.group()
def quality() -> None:
    """Data quality monitoring commands."""
    pass


@quality.command("report")
@click.option("--run-id", "-r", help="Specific run ID to analyze")
@click.option("--domain", "-d", help="Filter by domain")
def quality_report(run_id: str | None, domain: str | None) -> None:
    """Generate quality report for ingestion runs."""
    monitor = DataQualityMonitor()
    
    if run_id:
        from uuid import UUID
        report = monitor.analyze_run(UUID(run_id))
    else:
        report = monitor.get_latest_report(domain=domain)
    
    if not report:
        click.echo("No runs found to analyze.")
        return
    
    click.echo(f"\nQuality Report - Run {report.run_id}")
    click.echo("=" * 60)
    click.echo(f"Domain: {report.domain}")
    click.echo(f"Entity Type: {report.entity_type}")
    click.echo(f"Run Date: {report.run_date}")
    click.echo(f"Total Events: {report.total_events}")
    click.echo(f"Unique Listings: {report.unique_listings}")
    click.echo()
    click.echo("Quality Metrics:")
    click.echo(f"  Null Rate (Price): {report.null_rate_price:.1%}")
    click.echo(f"  Null Rate (Area): {report.null_rate_area:.1%}")
    click.echo(f"  Null Rate (District): {report.null_rate_district:.1%}")
    click.echo(f"  Invalid Rate (Price): {report.invalid_rate_price:.1%}")
    click.echo(f"  Uniqueness Rate: {report.uniqueness_rate:.1%}")
    click.echo()
    click.echo(f"Overall Quality Score: {report.quality_score:.1f}/100")
    click.echo(f"Status: {'✓ PASSING' if report.is_passing else '✗ FAILING'}")
    
    if report.issues:
        click.echo("\nIssues:")
        for issue in report.issues:
            click.echo(f"  - {issue}")


@quality.command("reliability")
def quality_reliability() -> None:
    """Show reliability summary across all sources."""
    monitor = DataQualityMonitor()
    summary = monitor.get_reliability_summary()
    
    if not summary:
        click.echo("No data available.")
        return
    
    click.echo("\nSource Reliability Summary")
    click.echo("=" * 70)
    click.echo(f"{'Domain':<20} {'Entity Type':<20} {'Runs':<8} {'Success%':<10} {'Last Run'}")
    click.echo("-" * 70)
    
    for item in summary:
        last_run = item["last_run"][:10] if item["last_run"] else "Never"
        click.echo(
            f"{item['domain']:<20} {item['entity_type']:<20} "
            f"{item['total_runs']:<8} {item['success_rate']:<10.1f} {last_run}"
        )


@cli.group()
def ai() -> None:
    """AI insight agent commands."""
    pass


@ai.command("market-report")
@click.option("--save", "-s", is_flag=True, help="Save report to file")
def ai_market_report(save: bool) -> None:
    """Generate AI market analysis report."""
    click.echo("Generating market analysis report...")
    
    agent = InsightAgent()
    report = agent.generate_market_report()
    
    click.echo(f"\n{report.content}")
    
    if save:
        filepath = report.save()
        click.echo(f"\n✓ Report saved to: {filepath}")


@ai.command("quality-report")
@click.option("--save", "-s", is_flag=True, help="Save report to file")
def ai_quality_report(save: bool) -> None:
    """Generate AI data quality assessment."""
    click.echo("Generating quality assessment...")
    
    monitor = DataQualityMonitor()
    quality_data = monitor.get_latest_report()
    
    if not quality_data:
        click.echo("No quality data available. Run an ingestion first.")
        return
    
    agent = InsightAgent()
    report = agent.generate_quality_report(quality_data.to_dict())
    
    click.echo(f"\n{report.content}")
    
    if save:
        filepath = report.save()
        click.echo(f"\n✓ Report saved to: {filepath}")


# =============================================================================
# Query Commands
# =============================================================================

@cli.group()
def query() -> None:
    """Query analytics data from the database."""
    pass


@query.command("market-summary")
@click.option("--district", "-d", help="Filter by district name")
@click.option("--date-from", type=click.DateTime(), help="Start date (YYYY-MM-DD)")
@click.option("--date-to", type=click.DateTime(), help="End date (YYYY-MM-DD)")
@click.option("--profile", "-p", help="Filter by ingestion profile")
@click.option("--format", "-f", "output_format", type=click.Choice(["table", "csv", "markdown"]), default="table")
def query_market_summary(district, date_from, date_to, profile, output_format):
    """Get market summary statistics by district."""
    engine = QueryEngine()
    result = engine.market_summary(
        district=district,
        date_from=date_from.date() if date_from else None,
        date_to=date_to.date() if date_to else None,
        profile=profile,
    )
    
    _output_result(result, output_format)


@query.command("listings")
@click.option("--district", "-d", help="Filter by district")
@click.option("--min-price", type=int, help="Minimum price")
@click.option("--max-price", type=int, help="Maximum price")
@click.option("--min-area", type=int, help="Minimum area (m²)")
@click.option("--max-area", type=int, help="Maximum area (m²)")
@click.option("--rooms", type=int, help="Number of rooms")
@click.option("--limit", "-l", type=int, default=20, help="Max results")
@click.option("--format", "-f", "output_format", type=click.Choice(["table", "csv", "markdown"]), default="table")
def query_listings(district, min_price, max_price, min_area, max_area, rooms, limit, output_format):
    """Query individual listings with filters."""
    engine = QueryEngine()
    result = engine.listings(
        district=district,
        min_price=min_price,
        max_price=max_price,
        min_area=min_area,
        max_area=max_area,
        rooms=rooms,
        limit=limit,
    )
    
    _output_result(result, output_format)


@query.command("runs")
@click.option("--limit", "-l", type=int, default=10, help="Max results")
@click.option("--format", "-f", "output_format", type=click.Choice(["table", "csv", "markdown"]), default="table")
def query_runs(limit, output_format):
    """Show recent ingestion runs."""
    engine = QueryEngine()
    result = engine.run_summary(limit=limit)
    _output_result(result, output_format)


@query.command("price-distribution")
@click.option("--district", "-d", help="Filter by district")
@click.option("--buckets", type=int, default=10, help="Number of histogram buckets")
@click.option("--format", "-f", "output_format", type=click.Choice(["table", "csv", "markdown"]), default="table")
def query_price_distribution(district, buckets, output_format):
    """Show price distribution histogram."""
    engine = QueryEngine()
    result = engine.price_distribution(district=district, buckets=buckets)
    _output_result(result, output_format)


def _output_result(result, output_format: str) -> None:
    """Output query result in specified format."""
    click.echo(f"({result.row_count} rows, {result.query_time_ms}ms)\n")
    
    if result.row_count == 0:
        click.echo("No results.")
        return
    
    if output_format == "csv":
        click.echo(result.to_csv())
    elif output_format == "markdown":
        click.echo(result.to_markdown())
    else:
        # Table format (default)
        _print_table(result.columns, result.rows)


def _print_table(columns: list[str], rows: list[tuple]) -> None:
    """Print a simple table."""
    from datetime import date, datetime
    
    # Calculate column widths
    widths = [len(c) for c in columns]
    for row in rows:
        for i, val in enumerate(row):
            if isinstance(val, float):
                val_str = f"{val:,.2f}"
            elif isinstance(val, int):
                val_str = f"{val:,}"
            elif isinstance(val, (datetime, date)):
                val_str = str(val)[:19]
            elif val is None:
                val_str = "-"
            else:
                val_str = str(val)[:40]
            widths[i] = max(widths[i], len(val_str))
    
    # Print header
    header = " | ".join(c.ljust(widths[i]) for i, c in enumerate(columns))
    click.echo(header)
    click.echo("-" * len(header))
    
    # Print rows
    for row in rows:
        formatted = []
        for i, val in enumerate(row):
            if isinstance(val, float):
                val_str = f"{val:,.2f}"
            elif isinstance(val, int):
                val_str = f"{val:,}"
            elif isinstance(val, (datetime, date)):
                val_str = str(val)[:19]
            elif val is None:
                val_str = "-"
            else:
                val_str = str(val)[:40]
            formatted.append(val_str.ljust(widths[i]))
        click.echo(" | ".join(formatted))


# =============================================================================
# Experiments Commands
# =============================================================================

@cli.group()
def experiments() -> None:
    """Experiment tracking and management."""
    pass


@experiments.command("list")
@click.option("--limit", "-l", type=int, default=20, help="Max results")
@click.option("--profile", "-p", help="Filter by profile")
@click.option("--status", "-s", help="Filter by status")
def experiments_list(limit, profile, status):
    """List recent experiment runs."""
    registry = ExperimentRegistry()
    runs = registry.list_runs(limit=limit, profile=profile, status=status)
    
    if not runs:
        click.echo("No experiments found.")
        return
    
    click.echo(f"\n{'Run ID':<38} {'Type':<12} {'Profile':<10} {'Status':<10} {'Listings':<8} {'Started'}")
    click.echo("-" * 100)
    
    for run in runs:
        started = run.started_at.strftime("%Y-%m-%d %H:%M") if run.started_at else "-"
        click.echo(
            f"{run.run_id:<38} {run.run_type:<12} {(run.profile_name or '-'):<10} "
            f"{run.status:<10} {run.total_listings_fetched:<8} {started}"
        )


@experiments.command("show")
@click.argument("run_id")
def experiments_show(run_id):
    """Show details of a specific experiment run."""
    registry = ExperimentRegistry()
    run = registry.get_run(run_id)
    
    if not run:
        click.echo(f"Run not found: {run_id}")
        return
    
    click.echo(f"\nExperiment Run: {run.run_id}")
    click.echo("=" * 60)
    click.echo(f"Type: {run.run_type}")
    click.echo(f"Profile: {run.profile_name or 'N/A'}")
    click.echo(f"Random Seed: {run.random_seed or 'N/A'}")
    click.echo(f"Domain: {run.domain}")
    click.echo(f"Entity Type: {run.entity_type}")
    click.echo(f"Status: {run.status}")
    click.echo(f"Started: {run.started_at}")
    click.echo(f"Completed: {run.completed_at or 'N/A'}")
    click.echo(f"Duration: {run.duration_seconds or 'N/A'}s")
    click.echo()
    click.echo("Metrics:")
    click.echo(f"  Total Listings: {run.total_listings_fetched}")
    click.echo(f"  Total Requests: {run.total_requests}")
    click.echo(f"  Cache Hit Ratio: {run.cache_hit_ratio:.1%}")
    
    if run.effective_params:
        click.echo()
        click.echo("Effective Parameters:")
        for key, val in run.effective_params.items():
            click.echo(f"  {key}: {val}")
    
    if run.error_summary:
        click.echo()
        click.echo(f"Error: {run.error_summary}")


@experiments.command("diff")
@click.argument("run_id_1")
@click.argument("run_id_2")
def experiments_diff(run_id_1, run_id_2):
    """Compare two experiment runs."""
    registry = ExperimentRegistry()
    comparison = registry.compare_runs(run_id_1, run_id_2)
    
    if "error" in comparison:
        click.echo(f"Error: {comparison['error']}")
        return
    
    click.echo("\nRun Comparison")
    click.echo("=" * 60)
    click.echo(f"{'Metric':<20} {'Run 1':<20} {'Run 2':<20}")
    click.echo("-" * 60)
    
    r1, r2 = comparison["run_1"], comparison["run_2"]
    click.echo(f"{'Profile':<20} {r1['profile'] or 'N/A':<20} {r2['profile'] or 'N/A':<20}")
    click.echo(f"{'Status':<20} {r1['status']:<20} {r2['status']:<20}")
    click.echo(f"{'Listings':<20} {r1['listings']:<20} {r2['listings']:<20}")
    
    d1 = f"{r1['duration']:.1f}s" if r1['duration'] else "N/A"
    d2 = f"{r2['duration']:.1f}s" if r2['duration'] else "N/A"
    click.echo(f"{'Duration':<20} {d1:<20} {d2:<20}")
    
    click.echo()
    click.echo("Differences:")
    diff = comparison["diff"]
    click.echo(f"  Listings delta: {diff['listings_delta']:+d}")
    click.echo(f"  Same profile: {diff['same_profile']}")
    click.echo(f"  Both successful: {diff['both_successful']}")


@experiments.command("run")
@click.option("--seed", "-s", type=int, help="Random seed for reproducibility")
@click.option("--mode", "-m", type=click.Choice(["dataset", "randomized"]), default="dataset", help="Experiment mode")
@click.option("--dataset-path", "-f", type=click.Path(exists=True), default="tests/fixtures/housing_sample.json", help="Path to dataset file")
@click.option("--limit", "-l", type=int, default=None, help="Maximum records to ingest")
def experiments_run(seed, mode, dataset_path, limit):
    """Run an experiment and generate a markdown report.
    
    Experiments are logged with full metadata and saved to reports/experiments/.
    
    Examples:
        cmi experiments run --mode dataset --limit 10
        cmi experiments run --mode randomized --seed 42 --limit 20
    """
    from cmi.experiments.runner import ExperimentRunner
    
    runner = ExperimentRunner()
    
    click.echo(f"Running experiment (mode={mode}, seed={seed or 'auto'})")
    click.echo("-" * 50)
    
    if mode == "dataset":
        result = runner.run_dataset_experiment(
            dataset_path=dataset_path,
            seed=seed,
            limit=limit,
        )
    else:  # randomized
        result = runner.run_randomized_experiment(
            seed=seed,
            dataset_path=dataset_path,
            limit=limit,
        )
    
    click.echo(f"\nExperiment ID: {result.experiment_id}")
    click.echo(f"Status: {result.status.upper()}")
    click.echo(f"Events: {result.event_count}")
    if result.duration_seconds:
        click.echo(f"Duration: {result.duration_seconds:.2f}s")
    if result.run_id:
        click.echo(f"Run ID: {result.run_id}")
    
    report_path = runner.reports_dir / f"{result.experiment_id}.md"
    click.echo(f"\n✓ Report saved: {report_path}")
    
    if result.error_message:
        click.echo(f"\n⚠️ Error: {result.error_message}", err=True)


@experiments.command("reports")
@click.option("--limit", "-l", type=int, default=10, help="Number of reports to show")
def experiments_reports(limit):
    """List recent experiment reports."""
    from cmi.experiments.runner import ExperimentRunner
    
    runner = ExperimentRunner()
    reports = runner.list_reports(limit=limit)
    
    if not reports:
        click.echo("No experiment reports found.")
        return
    
    click.echo(f"\nRecent Experiment Reports ({len(reports)}):")
    click.echo("-" * 60)
    
    for report in reports:
        click.echo(f"  {report.name}")


# =============================================================================
# Randomized Ingestion
# =============================================================================

#@cli.group("ingest")
#def ingest_group() -> None:
#    """Ingestion commands."""
#    pass


@ingest.command("random")
@click.option("--seed", "-s", type=int, help="Random seed for reproducibility")
@click.option("--profile", "-p", default="small", help="Base profile for bounds")
@click.option("--dry-run", is_flag=True, help="Show parameters without running")
@click.option("--live", is_flag=True, help="Actually fetch from live site (opt-in)")
def ingest_random(seed, profile, dry_run, live):
    """Run randomized ingestion experiment.
    
    Generates random parameters within safe bounds.
    Use --seed for reproducible runs.
    """
    randomizer = ProfileRandomizer()
    randomized = randomizer.generate(seed=seed, base_profile=profile)
    
    click.echo(f"\nRandomized Profile (seed={randomized.seed})")
    click.echo("=" * 50)
    click.echo(f"Districts: {', '.join(randomized.districts)}")
    click.echo(f"Price Range: ₺{randomized.price_min:,} - ₺{randomized.price_max:,}")
    if randomized.room_count_min:
        click.echo(f"Rooms: {randomized.room_count_min}-{randomized.room_count_max}")
    click.echo(f"Max Pages: {randomized.max_pages}")
    click.echo(f"Max Listings: {randomized.max_listings}")
    
    if dry_run:
        click.echo("\n[Dry run - no ingestion performed]")
        click.echo(f"\nTo run with same params: cmi ingest random --seed {randomized.seed}")
        return
    
    if not live:
        click.echo("\n⚠️  Live ingestion requires --live flag")
        click.echo("Run with: cmi ingest random --seed {seed} --live")
        return
    
    # Convert to FilterProfile and run
    filter_profile = randomized.to_filter_profile()
    click.echo(f"\nStarting randomized ingestion (seed={randomized.seed})...")
    
    from cmi.ingest.housing.scraper import HousingScraper
    scraper = HousingScraper(profile=filter_profile)
    
    try:
        result = scraper.run()
        click.echo(f"\n✓ Completed: {result['event_count']} listings ingested")
        click.echo(f"Run ID: {result['run_id']}")
    except Exception as e:
        click.echo(f"\n✗ Failed: {e}", err=True)
        raise click.Abort()


if __name__ == "__main__":
    cli()
