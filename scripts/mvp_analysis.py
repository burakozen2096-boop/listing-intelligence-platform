#!/usr/bin/env python3
"""
REFRACTOR ORCHESTRATOR (10 analyses)

This file must stay small.
All analytics live in: scripts/mvp/analyses.py

If your output shows "[1/9]" you are running the WRONG script.
This orchestrator will show "[0/10]".
"""

from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path
from datetime import datetime


PROJECT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PROJECT_DIR / "scripts"
LOG_DIR = PROJECT_DIR / "logs"
REPORTS_DIR = PROJECT_DIR / "reports" / "analysis"
CHARTS_DIR = REPORTS_DIR / "charts"


def load_dotenv_simple(dotenv_path: Path) -> None:
    """Load .env without external dependencies."""
    if not dotenv_path.exists():
        return
    for raw in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


def cleanup_legacy_charts():
    """
    Delete legacy PNG naming schemes that cause confusion.
    If Windows file locks block deletion, user can delete manually.
    """
    patterns = [
        "v*.png",
        "summary_*.png",
        "detailed_*.png",
        "combined_*.png",
    ]
    for pat in patterns:
        for p in CHARTS_DIR.glob(pat):
            try:
                p.unlink()
            except Exception:
                pass


def write_minimal_report(results: dict):
    """
    Minimal report (only if the refactor module doesn't provide one).
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    chart_files = [
        "01_summary_market_overview.png",
        "02_summary_churn_retention.png",
        "03_summary_price_distribution.png",
        "04_summary_neighborhood_growth.png",
        "05_summary_neighborhood_price_change.png",
        "06_detailed_availability_tiers.png",
        "07_detailed_minimum_nights.png",
        "08_detailed_review_quality.png",
        "09_detailed_host_professionalization.png",
        "10_combined_dataset_consistency.png",
    ]

    lines = []
    lines.append("# Amsterdam Airbnb MVP Analysis Report")
    lines.append(f"**Generated:** {now}")
    lines.append("")
    lines.append("## Charts")
    for f in chart_files:
        lines.append(f"### {f}")
        lines.append(f"![{f}](charts/{f})")
        lines.append("")
    (REPORTS_DIR / "AMSTERDAM_MVP_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    # Required: activate .env (your requirement)
    load_dotenv_simple(PROJECT_DIR / ".env")

    # Ensure imports work even if `scripts` isn't a Python package
    sys.path.insert(0, str(SCRIPTS_DIR))

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    # Optional: clear pycache to avoid confusion during refactors
    # (doesn't harm if folders don't exist)
    try:
        import shutil
        shutil.rmtree(SCRIPTS_DIR / "__pycache__", ignore_errors=True)
        shutil.rmtree(SCRIPTS_DIR / "mvp" / "__pycache__", ignore_errors=True)
    except Exception:
        pass

    print("=" * 60)
    print("Amsterdam Airbnb MVP Analysis Pipeline (REFRACTOR ORCHESTRATOR: 10 analyses)")
    print("=" * 60)

    try:
        # These MUST exist based on your pasted function list:
        from mvp.analyses import (
            run_sanity_checks,
            analysis_01_market_overview,
            analysis_02_churn_retention,
            analysis_03_price_distribution,
            analysis_04_neighborhood_growth,
            analysis_05_neighborhood_price_change,
            analysis_06_availability_tiers,
            analysis_07_minimum_nights,
            analysis_08_review_quality,
            analysis_09_host_professionalization,
            analysis_10_dataset_consistency,
        )

        # Connection should live in your queries module. If not, adjust import here.
        from mvp.queries import get_connection

        # Optional: if your analyses module provides generate_report, use it.
        try:
            from mvp.analyses import generate_report  # type: ignore
            has_report_fn = True
        except Exception:
            generate_report = None
            has_report_fn = False

    except Exception:
        tb = traceback.format_exc()
        (LOG_DIR / "analysis_import_crash.txt").write_text(tb, encoding="utf-8")
        print("[FATAL] Import failed. Traceback written to logs/analysis_import_crash.txt")
        print(tb)
        return 2

    # Clean legacy chart schemes
    cleanup_legacy_charts()

    try:
        conn = get_connection()
    except Exception:
        tb = traceback.format_exc()
        (LOG_DIR / "analysis_db_crash.txt").write_text(tb, encoding="utf-8")
        print("[FATAL] DB connection failed. Traceback written to logs/analysis_db_crash.txt")
        print(tb)
        return 3

    try:
        print("\n[0/10] Sanity checks...")
        sanity = run_sanity_checks(conn)
        if not sanity.get("passed", False):
            print("[FATAL] Sanity failed.")
            for w in sanity.get("warnings", []):
                print(" -", w)
            return 4

        results = {}

        print("[1/10] 01 Market Overview")
        results["01"] = analysis_01_market_overview(conn)

        print("[2/10] 02 Churn & Retention")
        results["02"] = analysis_02_churn_retention(conn)

        print("[3/10] 03 Price Distribution")
        results["03"] = analysis_03_price_distribution(conn)

        print("[4/10] 04 Neighborhood Growth")
        results["04"] = analysis_04_neighborhood_growth(conn)

        print("[5/10] 05 Neighborhood Price Change")
        results["05"] = analysis_05_neighborhood_price_change(conn)

        print("[6/10] 06 Availability Tiers")
        results["06"] = analysis_06_availability_tiers(conn)

        print("[7/10] 07 Minimum Nights")
        results["07"] = analysis_07_minimum_nights(conn)

        print("[8/10] 08 Review Quality")
        results["08"] = analysis_08_review_quality(conn)

        print("[9/10] 09 Host Professionalization")
        results["09"] = analysis_09_host_professionalization(conn)

        print("[10/10] 10 Dataset Consistency")
        results["10"] = analysis_10_dataset_consistency(conn)

        print("\nReport...")
        if has_report_fn and generate_report is not None:
            generate_report(sanity, results)
        else:
            write_minimal_report(results)

        print("\n" + "=" * 60)
        print("DONE")
        print("Charts:", CHARTS_DIR)
        print("Report:", REPORTS_DIR / "AMSTERDAM_MVP_REPORT.md")
        print("=" * 60)
        return 0

    except Exception:
        tb = traceback.format_exc()
        (LOG_DIR / "analysis_runtime_crash.txt").write_text(tb, encoding="utf-8")
        print("[FATAL] Analysis crashed. Traceback written to logs/analysis_runtime_crash.txt")
        print(tb)
        return 10

    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
