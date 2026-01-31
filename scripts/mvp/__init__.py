"""
Amsterdam Airbnb MVP Analysis Module

This package contains the analysis pipeline split into:
- queries.py: SQL queries and data fetching helpers
- charts.py: Chart styling helpers and savefig wrapper
- analyses.py: 10 analysis functions (01-10)
"""

from .queries import get_connection, DB_CONFIG, MVP_SNAPSHOTS, SNAPSHOT_LABELS, CITY
from .charts import CHARTS_DIR, REPORT_PATH, save_chart, setup_chart_style, clean_old_charts
from .analyses import (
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

__all__ = [
    'get_connection',
    'DB_CONFIG',
    'MVP_SNAPSHOTS',
    'SNAPSHOT_LABELS',
    'CITY',
    'CHARTS_DIR',
    'REPORT_PATH',
    'save_chart',
    'setup_chart_style',
    'clean_old_charts',
    'run_sanity_checks',
    'analysis_01_market_overview',
    'analysis_02_churn_retention',
    'analysis_03_price_distribution',
    'analysis_04_neighborhood_growth',
    'analysis_05_neighborhood_price_change',
    'analysis_06_availability_tiers',
    'analysis_07_minimum_nights',
    'analysis_08_review_quality',
    'analysis_09_host_professionalization',
    'analysis_10_dataset_consistency',
]
