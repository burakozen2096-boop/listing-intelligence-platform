#!/usr/bin/env python3
"""
Amsterdam Airbnb MVP Analysis Pipeline - Orchestrator

Runs 10 meaningful analyses and generates charts + report.

Usage (Windows CMD):
    .venv\\Scripts\\python.exe scripts\\mvp_analysis.py

Output:
    - reports/analysis/charts/01_*.png through 10_*.png
    - reports/analysis/AMSTERDAM_MVP_REPORT.md
"""

import sys
from datetime import datetime
from pathlib import Path

# Add scripts directory to path for imports
SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

from mvp.queries import get_connection, MVP_SNAPSHOTS, DB_CONFIG
from mvp.charts import (
    CHARTS_DIR, REPORT_PATH, CHART_NAMES, LOGS_DIR,
    setup_chart_style, ensure_dirs, clean_old_charts,
)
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


def generate_report(sanity_results: dict, insights: dict):
    """Generate the MVP markdown report with all 10 analyses."""
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    report = f"""# Amsterdam Airbnb MVP Analysis Report

**Generated:** {now}  
**City:** Amsterdam  
**Snapshots Analyzed:** {', '.join(MVP_SNAPSHOTS)}  
**Dataset Types:** listings_summary, listings_detailed

---

## Executive Summary

This report analyzes Amsterdam's Airbnb market across 3 quarterly snapshots (Dec 2023 - Jun 2024), 
covering ~27,000 total listings. Key findings:

"""
    
    # Add key insights
    if 'market_overview' in insights:
        report += f"- **Market Growth:** {insights['market_overview']}\n"
    if 'churn' in insights:
        report += f"- **Market Stability:** {insights['churn']}\n"
    if 'price' in insights:
        report += f"- **Pricing Trends:** {insights['price']}\n"
    
    report += f"""
---

## Data Quality & Sanity Checks

### Snapshot Counts

| Dataset Type | Snapshot | Listings |
|-------------|----------|----------|
"""
    
    for snap in MVP_SNAPSHOTS:
        summary_count = sanity_results['summary_counts'].get(snap, 0)
        detailed_count = sanity_results['detailed_counts'].get(snap, 0)
        report += f"| listings_summary | {snap} | {summary_count:,} |\n"
        report += f"| listings_detailed | {snap} | {detailed_count:,} |\n"
    
    if sanity_results['warnings']:
        report += "\n### Warnings\n"
        for w in sanity_results['warnings']:
            report += f"- {w}\n"
    
    report += """
---

## Summary Data Analyses (01-05)

### 01. Market Overview
![Market Overview](charts/01_summary_market_overview.png)

"""
    report += f"**Insight:** {insights.get('market_overview', 'N/A')}\n\n"
    
    report += """### 02. Churn & Retention
![Churn Retention](charts/02_summary_churn_retention.png)

"""
    report += f"**Insight:** {insights.get('churn', 'N/A')}\n\n"
    
    report += """### 03. Price Distribution
![Price Distribution](charts/03_summary_price_distribution.png)

"""
    report += f"**Insight:** {insights.get('price', 'N/A')}\n\n"
    
    report += """### 04. Neighborhood Growth
![Neighborhood Growth](charts/04_summary_neighborhood_growth.png)

"""
    report += f"**Insight:** {insights.get('neighborhood_growth', 'N/A')}\n\n"
    
    report += """### 05. Neighborhood Price Changes
![Neighborhood Prices](charts/05_summary_neighborhood_price.png)

"""
    report += f"**Insight:** {insights.get('neighborhood_price', 'N/A')}\n\n"
    
    report += """---

## Detailed Data Analyses (06-09)

### 06. Availability Tiers
![Availability](charts/06_detailed_availability_tiers.png)

"""
    report += f"**Insight:** {insights.get('availability', 'N/A')}\n\n"
    
    report += """### 07. Minimum Nights Requirements
![Minimum Nights](charts/07_detailed_minimum_nights.png)

"""
    report += f"**Insight:** {insights.get('min_nights', 'N/A')}\n\n"
    
    report += """### 08. Review Quality
![Review Quality](charts/08_detailed_review_quality.png)

"""
    report += f"**Insight:** {insights.get('reviews', 'N/A')}\n\n"
    
    report += """### 09. Host Professionalization
![Host Professionalization](charts/09_detailed_host_professionalization.png)

"""
    report += f"**Insight:** {insights.get('host_prof', 'N/A')}\n\n"
    
    report += """---

## Combined Analysis (10)

### 10. Dataset Consistency
![Dataset Consistency](charts/10_combined_consistency.png)

"""
    report += f"**Insight:** {insights.get('consistency', 'N/A')}\n\n"
    
    report += """---

## Methodology

- **Outlier Handling:** IQR-based filtering (Q1 - 3*IQR to Q3 + 3*IQR) for price data
- **Neighborhood Filtering:** Only neighborhoods with 50+ listings included in growth analysis
- **Review Coverage:** Listings with at least 1 review and a rating score
- **Host Professionalization:** Based on calculated_host_listings_count field

---

## Reproducibility

To regenerate this analysis (Windows CMD):

```cmd
REM Ensure database is running
docker-compose up -d

REM Activate environment
call .venv\\Scripts\\activate.bat
set PYTHONIOENCODING=utf-8

REM Run dbt models
cd dbt_project
..\\.venv\\Scripts\\dbt.exe run
cd ..

REM Run analysis
.venv\\Scripts\\python.exe scripts\\mvp_analysis.py
```

---

*Report generated by the Listing Intelligence Platform MVP*
"""
    
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Report saved to: {REPORT_PATH}")


def main():
    """Run all 10 analyses and generate report."""
    print("=" * 60)
    print("Amsterdam Airbnb MVP Analysis Pipeline")
    print("=" * 60)
    
    # Setup
    setup_chart_style()
    ensure_dirs()
    
    # Clean old charts
    print("\n[0/11] Cleaning legacy charts...")
    clean_old_charts()
    
    # Connect to database
    try:
        conn = get_connection()
        print(f"\nConnected to database: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    except Exception as e:
        print(f"ERROR: Could not connect to database: {e}")
        sys.exit(1)
    
    # Run sanity checks
    print("\n[1/11] Running sanity checks...")
    sanity_results = run_sanity_checks(conn)
    
    print(f"  Summary counts: {sanity_results['summary_counts']}")
    print(f"  Detailed counts: {sanity_results['detailed_counts']}")
    
    if sanity_results['warnings']:
        print(f"  Warnings: {len(sanity_results['warnings'])}")
        for w in sanity_results['warnings']:
            print(f"    - {w}")
    
    if not sanity_results['passed']:
        print("ERROR: Sanity checks failed. Missing required snapshots.")
        conn.close()
        sys.exit(1)
    
    # Run all 10 analyses
    insights = {}
    
    print("\n[2/11] Analysis 01: Market Overview...")
    result = analysis_01_market_overview(conn)
    insights['market_overview'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[3/11] Analysis 02: Churn & Retention...")
    result = analysis_02_churn_retention(conn)
    insights['churn'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[4/11] Analysis 03: Price Distribution...")
    result = analysis_03_price_distribution(conn)
    insights['price'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[5/11] Analysis 04: Neighborhood Growth...")
    result = analysis_04_neighborhood_growth(conn)
    insights['neighborhood_growth'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[6/11] Analysis 05: Neighborhood Price Changes...")
    result = analysis_05_neighborhood_price_change(conn)
    insights['neighborhood_price'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[7/11] Analysis 06: Availability Tiers...")
    result = analysis_06_availability_tiers(conn)
    insights['availability'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[8/11] Analysis 07: Minimum Nights...")
    result = analysis_07_minimum_nights(conn)
    insights['min_nights'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[9/11] Analysis 08: Review Quality...")
    result = analysis_08_review_quality(conn)
    insights['reviews'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[10/11] Analysis 09: Host Professionalization...")
    result = analysis_09_host_professionalization(conn)
    insights['host_prof'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    print("\n[11/11] Analysis 10: Dataset Consistency...")
    result = analysis_10_dataset_consistency(conn)
    insights['consistency'] = result.get('insight', 'N/A') if isinstance(result, dict) else 'N/A'
    
    # Generate report
    print("\nGenerating report...")
    generate_report(sanity_results, insights)
    
    conn.close()
    
    # Summary
    print("\n" + "=" * 60)
    print("Analysis complete!")
    print(f"Charts saved to: {CHARTS_DIR}")
    print(f"Report saved to: {REPORT_PATH}")
    print("\nGenerated charts:")
    for num, name in sorted(CHART_NAMES.items()):
        chart_path = CHARTS_DIR / name
        status = "OK" if chart_path.exists() else "MISSING"
        print(f"  [{status}] {name}")
    print("=" * 60)


if __name__ == '__main__':
    main()
