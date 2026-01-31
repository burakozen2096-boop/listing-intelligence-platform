"""
Chart styling helpers and savefig wrapper for MVP analysis.

Consistent styling across all 10 analyses:
- figsize: (12, 6) landscape or (12, 7) for long labels
- title format: "NN. <Title> - Amsterdam Airbnb"
- currency: EUR with thousand separators
- counts: 8.7k style formatting
- percentages: 0-100% with % labels
- dpi: 150, bbox_inches='tight'
"""

import os
from pathlib import Path
from typing import Optional, Tuple
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

# Paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
CHARTS_DIR = PROJECT_DIR / 'reports' / 'analysis' / 'charts'
REPORT_PATH = PROJECT_DIR / 'reports' / 'analysis' / 'AMSTERDAM_MVP_REPORT.md'
LOGS_DIR = PROJECT_DIR / 'logs'

# Professional color palette
COLORS = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']

# Chart naming pattern: NN_type_name.png
CHART_NAMES = {
    1: '01_summary_market_overview.png',
    2: '02_summary_churn_retention.png',
    3: '03_summary_price_distribution.png',
    4: '04_summary_neighborhood_growth.png',
    5: '05_summary_neighborhood_price.png',
    6: '06_detailed_availability_tiers.png',
    7: '07_detailed_minimum_nights.png',
    8: '08_detailed_review_quality.png',
    9: '09_detailed_host_professionalization.png',
    10: '10_combined_consistency.png',
}


def setup_chart_style():
    """Setup consistent matplotlib style."""
    plt.rcParams['font.size'] = 10
    plt.rcParams['axes.titlesize'] = 12
    plt.rcParams['axes.labelsize'] = 10
    plt.rcParams['figure.dpi'] = 150
    plt.rcParams['axes.spines.top'] = False
    plt.rcParams['axes.spines.right'] = False


def ensure_dirs():
    """Ensure output directories exist."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def clean_old_charts():
    """Remove legacy chart files with old naming conventions."""
    if not CHARTS_DIR.exists():
        return
    
    legacy_patterns = [
        'v1_', 'v2_', 'v3_', 'v4_', 'v5_',
        'summary_01_', 'summary_02_', 'summary_03_', 'summary_04_',
        'detailed_05_', 'detailed_06_', 'detailed_07_',
        'combined_08_',
    ]
    
    deleted = []
    failed = []
    
    for f in CHARTS_DIR.glob('*.png'):
        filename = f.name
        for pattern in legacy_patterns:
            if filename.startswith(pattern):
                try:
                    f.unlink()
                    deleted.append(filename)
                except Exception as e:
                    failed.append((filename, str(e)))
                break
    
    if deleted:
        print(f"  Cleaned {len(deleted)} legacy chart(s)")
    if failed:
        print(f"  WARNING: Could not delete {len(failed)} file(s):")
        for name, err in failed:
            print(f"    - {name}: {err}")


def get_chart_path(chart_num: int) -> Path:
    """Get the path for a chart by number."""
    if chart_num not in CHART_NAMES:
        raise ValueError(f"Invalid chart number: {chart_num}")
    return CHARTS_DIR / CHART_NAMES[chart_num]


def save_chart(chart_num: int, fig: Optional[plt.Figure] = None):
    """Save chart with consistent settings."""
    path = get_chart_path(chart_num)
    if fig is None:
        fig = plt.gcf()
    fig.savefig(path, dpi=150, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close(fig)
    print(f"    Saved: {CHART_NAMES[chart_num]}")


def format_count(val: float) -> str:
    """Format count as human-readable (e.g., 8.7k)."""
    if val >= 1_000_000:
        return f'{val/1_000_000:.1f}M'
    elif val >= 1_000:
        return f'{val/1_000:.1f}k'
    else:
        return f'{val:.0f}'


def format_currency(val: float) -> str:
    """Format as EUR currency."""
    return f'€{val:,.0f}'


def format_pct(val: float) -> str:
    """Format as percentage."""
    return f'{val:.1f}%'


def count_formatter():
    """Return a matplotlib formatter for counts."""
    return ticker.FuncFormatter(lambda x, p: format_count(x))


def currency_formatter():
    """Return a matplotlib formatter for EUR."""
    return ticker.FuncFormatter(lambda x, p: format_currency(x))


def create_figure(figsize: Tuple[int, int] = (12, 6)) -> Tuple[plt.Figure, plt.Axes]:
    """Create a figure with consistent styling."""
    fig, ax = plt.subplots(figsize=figsize)
    return fig, ax


def create_subplots(nrows: int, ncols: int, figsize: Tuple[int, int] = (14, 6)) -> Tuple[plt.Figure, np.ndarray]:
    """Create subplots with consistent styling."""
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize)
    return fig, axes


def add_bar_labels(ax: plt.Axes, bars, fmt: str = 'count', offset: float = 0.02):
    """Add labels to bars.
    
    Args:
        ax: Matplotlib axes
        bars: Bar container
        fmt: 'count', 'currency', 'pct', or 'raw'
        offset: Vertical offset as fraction of y-range
    """
    y_min, y_max = ax.get_ylim()
    y_range = y_max - y_min
    
    for bar in bars:
        val = bar.get_height()
        if fmt == 'count':
            label = format_count(val)
        elif fmt == 'currency':
            label = format_currency(val)
        elif fmt == 'pct':
            label = format_pct(val)
        else:
            label = f'{val:.0f}'
        
        ax.text(bar.get_x() + bar.get_width()/2, val + y_range * offset,
                label, ha='center', va='bottom', fontsize=10, fontweight='bold')


def set_title(ax: plt.Axes, chart_num: int, title: str):
    """Set chart title with consistent format."""
    ax.set_title(f'{chart_num:02d}. {title} - Amsterdam Airbnb', 
                 fontsize=13, fontweight='bold', pad=10)


def annotate_outlier(ax: plt.Axes, x, y, label: str, color: str = 'red'):
    """Add annotation for outlier/highlight."""
    ax.annotate(label, xy=(x, y), xytext=(10, 10), textcoords='offset points',
                fontsize=9, color=color, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=color, lw=1))


def expand_ylim(ax: plt.Axes, data, padding: float = 0.15):
    """Expand y-axis limits to show small differences."""
    y_min = min(data) * (1 - padding)
    y_max = max(data) * (1 + padding)
    ax.set_ylim(y_min, y_max)
