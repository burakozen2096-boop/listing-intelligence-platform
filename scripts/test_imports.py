#!/usr/bin/env python3
"""Test imports for MVP analysis module."""
import sys
from pathlib import Path

# Ensure scripts dir is in path
SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))

output_file = SCRIPT_DIR.parent / 'logs' / 'import_test.txt'
output_file.parent.mkdir(exist_ok=True)

results = []

try:
    from mvp.queries import get_connection, DB_CONFIG, MVP_SNAPSHOTS
    results.append("OK: mvp.queries imported")
except Exception as e:
    results.append(f"FAIL: mvp.queries - {e}")

try:
    from mvp.charts import CHARTS_DIR, save_chart, setup_chart_style
    results.append("OK: mvp.charts imported")
except Exception as e:
    results.append(f"FAIL: mvp.charts - {e}")

try:
    from mvp.analyses import run_sanity_checks, analysis_01_market_overview
    results.append("OK: mvp.analyses imported")
except Exception as e:
    results.append(f"FAIL: mvp.analyses - {e}")

try:
    conn = get_connection()
    results.append(f"OK: Database connection to {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    conn.close()
except Exception as e:
    results.append(f"FAIL: Database connection - {e}")

# Write results
with open(output_file, 'w') as f:
    f.write('\n'.join(results))

print('\n'.join(results))
