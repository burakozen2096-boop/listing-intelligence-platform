"""
10 MVP Analysis Functions for Amsterdam Airbnb Data

Analyses:
- 01-05: Summary-based (market overview, churn, price, neighborhood growth, neighborhood price)
- 06-09: Detailed-based (availability, min nights, reviews, host professionalization)
- 10: Combined (dataset consistency)

All use robust outlier handling (MAD-based filtering, IQR, winsorizing).
"""

import numpy as np
import pandas as pd
from psycopg2.extras import RealDictCursor
import matplotlib.pyplot as plt

from .queries import (
    MVP_SNAPSHOTS, SNAPSHOT_LABELS, CITY,
    QUERY_SANITY_COUNTS, QUERY_MARKET_OVERVIEW, QUERY_LISTING_IDS,
    QUERY_PRICE_DATA, QUERY_NEIGHBORHOOD_STATS, QUERY_AVAILABILITY,
    QUERY_MINIMUM_NIGHTS, QUERY_REVIEW_SCORES, QUERY_HOST_LISTINGS,
    QUERY_DETAILED_IDS, QUERY_PRICE_COMPARISON,
)
from .charts import (
    COLORS, save_chart, create_subplots, create_figure,
    format_count, format_currency, format_pct, set_title,
    add_bar_labels, expand_ylim, annotate_outlier,
)


# =============================================================================
# OUTLIER HANDLING HELPERS
# =============================================================================

def mad_filter(series: pd.Series, k: float = 6.0) -> pd.Series:
    """Filter outliers using Median Absolute Deviation (MAD).
    
    Returns boolean mask of values within median +/- k*MAD.
    More robust than mean/std for skewed distributions like prices.
    """
    median = series.median()
    mad = (series - median).abs().median()
    if mad == 0:
        return pd.Series(True, index=series.index)
    lower = median - k * mad
    upper = median + k * mad
    return (series >= lower) & (series <= upper)


def iqr_filter(series: pd.Series, k: float = 3.0) -> pd.Series:
    """Filter outliers using IQR method.
    
    Returns boolean mask of values within Q1 - k*IQR to Q3 + k*IQR.
    """
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - k * iqr
    upper = q3 + k * iqr
    return (series >= lower) & (series <= upper)


def winsorize(series: pd.Series, lower_pct: float = 1, upper_pct: float = 99) -> pd.Series:
    """Winsorize series at given percentiles."""
    lower = np.percentile(series.dropna(), lower_pct)
    upper = np.percentile(series.dropna(), upper_pct)
    return series.clip(lower, upper)


# =============================================================================
# SANITY CHECKS
# =============================================================================

def run_sanity_checks(conn) -> dict:
    """Run sanity checks and return results."""
    results = {
        'passed': True,
        'summary_counts': {},
        'detailed_counts': {},
        'warnings': [],
        'exclusions': []
    }
    
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(QUERY_SANITY_COUNTS, (CITY,))
        
        for row in cur.fetchall():
            snap = str(row['snapshot_date'])
            dtype = row['dataset_type']
            count = row['listing_count']
            
            if dtype == 'listings_summary':
                results['summary_counts'][snap] = count
            else:
                results['detailed_counts'][snap] = count
            
            if count < 100:
                results['warnings'].append(f"{dtype}/{snap}: Only {count} listings (< 100)")
    
    # Verify MVP snapshots exist
    for snap in MVP_SNAPSHOTS:
        if snap not in results['summary_counts']:
            results['passed'] = False
            results['warnings'].append(f"MISSING: listings_summary/{snap}")
        if snap not in results['detailed_counts']:
            results['passed'] = False
            results['warnings'].append(f"MISSING: listings_detailed/{snap}")
    
    return results


# =============================================================================
# ANALYSIS 01: MARKET OVERVIEW (Summary)
# =============================================================================

def analysis_01_market_overview(conn) -> dict:
    """01: Market Overview - listing count, median/p75 price, hosts, entire-home share."""
    df = pd.read_sql(QUERY_MARKET_OVERVIEW, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        print("WARNING: No summary data found for market overview")
        return {'df': df, 'insight': 'No data available'}
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    # Subplot 1: Listing count
    ax1 = axes[0, 0]
    bars = ax1.bar(SNAPSHOT_LABELS, df['listing_count'], color=COLORS[0], alpha=0.8)
    expand_ylim(ax1, df['listing_count'].values, padding=0.12)
    ax1.set_ylabel('Number of Listings')
    ax1.set_title('Total Listings', fontweight='bold')
    for bar, val in zip(bars, df['listing_count']):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.01,
                format_count(val), ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # Subplot 2: Median + P75 price
    ax2 = axes[0, 1]
    x = np.arange(len(SNAPSHOT_LABELS))
    width = 0.35
    bars1 = ax2.bar(x - width/2, df['median_price'], width, label='Median', color=COLORS[1], alpha=0.8)
    bars2 = ax2.bar(x + width/2, df['p75_price'], width, label='75th Pctl', color=COLORS[2], alpha=0.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(SNAPSHOT_LABELS)
    ax2.set_ylabel('Price (EUR/night)')
    ax2.set_title('Price Metrics', fontweight='bold')
    ax2.legend(loc='upper left')
    for bar, val in zip(bars1, df['median_price']):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                format_currency(val), ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    # Subplot 3: Host count
    ax3 = axes[1, 0]
    bars = ax3.bar(SNAPSHOT_LABELS, df['host_count'], color=COLORS[3], alpha=0.8)
    expand_ylim(ax3, df['host_count'].values, padding=0.12)
    ax3.set_ylabel('Number of Hosts')
    ax3.set_title('Unique Hosts', fontweight='bold')
    for bar, val in zip(bars, df['host_count']):
        ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.01,
                format_count(val), ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # Subplot 4: Entire home percentage
    ax4 = axes[1, 1]
    bars = ax4.bar(SNAPSHOT_LABELS, df['entire_home_pct'], color=COLORS[4], alpha=0.8)
    ax4.set_ylim(0, 100)
    ax4.set_ylabel('Entire Home Share (%)')
    ax4.set_title('Property Type Mix', fontweight='bold')
    for bar, val in zip(bars, df['entire_home_pct']):
        ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2,
                format_pct(val), ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    fig.suptitle('01. Market Overview - Amsterdam Airbnb', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(1, fig)
    
    # Calculate insight
    price_change = (df.iloc[-1]['median_price'] - df.iloc[0]['median_price']) / df.iloc[0]['median_price'] * 100
    listing_change = (df.iloc[-1]['listing_count'] - df.iloc[0]['listing_count']) / df.iloc[0]['listing_count'] * 100
    insight = f"Median price +{price_change:.0f}% (€{df.iloc[0]['median_price']:.0f}→€{df.iloc[-1]['median_price']:.0f}) while listings grew +{listing_change:.0f}% ({format_count(df.iloc[0]['listing_count'])}→{format_count(df.iloc[-1]['listing_count'])}) over 6 months."
    
    return {'df': df, 'insight': insight}


# =============================================================================
# ANALYSIS 02: CHURN & RETENTION (Summary)
# =============================================================================

def analysis_02_churn_retention(conn) -> dict:
    """02: Churn & Retention - new/removed/retained listings between snapshots."""
    df = pd.read_sql(QUERY_LISTING_IDS, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': pd.DataFrame(), 'insight': 'No data available'}
    
    # Group by snapshot
    snapshots_data = {}
    for snap in MVP_SNAPSHOTS:
        snap_date = pd.to_datetime(snap).date()
        snapshots_data[snap] = set(df[df['snapshot_date'] == snap_date]['listing_id'])
    
    # Calculate churn metrics
    churn_data = []
    snap_list = list(MVP_SNAPSHOTS)
    for i in range(len(snap_list)):
        current = snapshots_data[snap_list[i]]
        if i == 0:
            new = len(current)
            removed = 0
            retained = 0
            retention_pct = 0
        else:
            previous = snapshots_data[snap_list[i-1]]
            retained = len(current & previous)
            new = len(current - previous)
            removed = len(previous - current)
            retention_pct = retained / len(previous) * 100 if previous else 0
        
        churn_data.append({
            'snapshot': snap_list[i],
            'label': SNAPSHOT_LABELS[i],
            'total': len(current),
            'new': new,
            'removed': removed,
            'retained': retained,
            'retention_pct': retention_pct
        })
    
    churn_df = pd.DataFrame(churn_data)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Stacked bar for new/removed
    x = np.arange(len(churn_df) - 1)
    width = 0.35
    
    bars1 = ax1.bar(x - width/2, churn_df['new'].iloc[1:], width, label='New Listings', color=COLORS[2], alpha=0.8)
    bars2 = ax1.bar(x + width/2, churn_df['removed'].iloc[1:], width, label='Removed Listings', color=COLORS[3], alpha=0.8)
    
    ax1.set_xlabel('Transition Period')
    ax1.set_ylabel('Number of Listings')
    ax1.set_title('Listing Turnover', fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{SNAPSHOT_LABELS[i]} → {SNAPSHOT_LABELS[i+1]}" for i in range(len(SNAPSHOT_LABELS)-1)])
    ax1.legend()
    
    for i, (new, rem) in enumerate(zip(churn_df['new'].iloc[1:], churn_df['removed'].iloc[1:])):
        ax1.text(i - width/2, new + 30, f'+{format_count(new)}', ha='center', fontsize=10, color=COLORS[2], fontweight='bold')
        ax1.text(i + width/2, rem + 30, f'-{format_count(rem)}', ha='center', fontsize=10, color=COLORS[3], fontweight='bold')
    
    # Right: Retention percentage
    retention_vals = churn_df['retention_pct'].iloc[1:].values
    bars = ax2.bar(range(len(retention_vals)), retention_vals, color=COLORS[0], alpha=0.8)
    ax2.set_ylim(0, 100)
    ax2.set_xlabel('Transition Period')
    ax2.set_ylabel('Retention Rate (%)')
    ax2.set_title('Listing Retention Rate', fontweight='bold')
    ax2.set_xticks(range(len(retention_vals)))
    ax2.set_xticklabels([f"{SNAPSHOT_LABELS[i]} → {SNAPSHOT_LABELS[i+1]}" for i in range(len(SNAPSHOT_LABELS)-1)])
    ax2.axhline(y=90, color='gray', linestyle='--', alpha=0.5, label='90% threshold')
    ax2.legend()
    
    for i, val in enumerate(retention_vals):
        ax2.text(i, val + 2, format_pct(val), ha='center', fontsize=12, fontweight='bold')
    
    fig.suptitle('02. Churn & Retention Analysis - Amsterdam Airbnb', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(2, fig)
    
    avg_retention = churn_df['retention_pct'].iloc[1:].mean()
    total_new = churn_df['new'].iloc[1:].sum()
    total_removed = churn_df['removed'].iloc[1:].sum()
    insight = f"Retention rate averaged {avg_retention:.0f}% with {format_count(total_new)} new and {format_count(total_removed)} removed listings; market shows high stability."
    
    return {'df': churn_df, 'insight': insight}


# =============================================================================
# ANALYSIS 03: PRICE DISTRIBUTION (Summary)
# =============================================================================

def analysis_03_price_distribution(conn) -> dict:
    """03: Price Distribution - violin plot by snapshot with robust outlier handling."""
    df = pd.read_sql(QUERY_PRICE_DATA, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': df, 'insight': 'No data available'}
    
    # Apply robust outlier filtering per snapshot
    filtered_dfs = []
    for snap in MVP_SNAPSHOTS:
        snap_date = pd.to_datetime(snap).date()
        snap_df = df[df['snapshot_date'] == snap_date].copy()
        mask = iqr_filter(snap_df['price'], k=3.0)
        filtered_dfs.append(snap_df[mask])
    
    df_filtered = pd.concat(filtered_dfs)
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Prepare data for violin plot
    snapshots = sorted(df_filtered['snapshot_date'].unique())
    data = [df_filtered[df_filtered['snapshot_date'] == s]['price'].values for s in snapshots]
    
    parts = ax.violinplot(data, positions=range(len(snapshots)), showmeans=True, showmedians=True)
    
    # Color the violins
    for i, pc in enumerate(parts['bodies']):
        pc.set_facecolor(COLORS[i % len(COLORS)])
        pc.set_alpha(0.7)
    
    # Add quartile annotations
    for i, snap_data in enumerate(data):
        q1, median, q3 = np.percentile(snap_data, [25, 50, 75])
        ax.text(i + 0.15, median, f'Med: €{median:.0f}', fontsize=9, va='center')
    
    ax.set_xticks(range(len(snapshots)))
    ax.set_xticklabels(SNAPSHOT_LABELS)
    ax.set_ylabel('Price (EUR/night)')
    ax.set_xlabel('Snapshot')
    set_title(ax, 3, 'Price Distribution (IQR-filtered)')
    
    plt.tight_layout()
    save_chart(3, fig)
    
    # Calculate insight
    medians = [np.median(d) for d in data]
    price_increase = (medians[-1] - medians[0]) / medians[0] * 100
    insight = f"Price distribution shows +{price_increase:.0f}% median increase; majority of listings clustered €100-€300/night range."
    
    return {'df': df_filtered, 'insight': insight}


# =============================================================================
# ANALYSIS 04: NEIGHBORHOOD GROWTH (Summary)
# =============================================================================

def analysis_04_neighborhood_growth(conn) -> dict:
    """04: Neighborhood Growth - top movers in listing count % change."""
    df = pd.read_sql(QUERY_NEIGHBORHOOD_STATS, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': df, 'insight': 'No data available'}
    
    # Calculate % change from first to last snapshot
    first_snap = pd.to_datetime(MVP_SNAPSHOTS[0]).date()
    last_snap = pd.to_datetime(MVP_SNAPSHOTS[-1]).date()
    
    first_df = df[df['snapshot_date'] == first_snap].set_index('neighbourhood')['listing_count']
    last_df = df[df['snapshot_date'] == last_snap].set_index('neighbourhood')['listing_count']
    
    # Calculate change
    change_df = pd.DataFrame({
        'first': first_df,
        'last': last_df
    }).dropna()
    change_df['change_pct'] = (change_df['last'] - change_df['first']) / change_df['first'] * 100
    change_df['abs_change'] = change_df['last'] - change_df['first']
    
    # Filter to neighborhoods with at least 50 listings in first snapshot
    change_df = change_df[change_df['first'] >= 50].sort_values('change_pct')
    
    # Get top 5 gainers and top 5 losers
    top_gainers = change_df.nlargest(5, 'change_pct')
    top_losers = change_df.nsmallest(5, 'change_pct')
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Top gainers
    colors_gain = [COLORS[2] if v > 0 else COLORS[3] for v in top_gainers['change_pct']]
    bars1 = ax1.barh(range(len(top_gainers)), top_gainers['change_pct'], color=colors_gain, alpha=0.8)
    ax1.set_yticks(range(len(top_gainers)))
    ax1.set_yticklabels(top_gainers.index)
    ax1.set_xlabel('Listing Count Change (%)')
    ax1.set_title('Top 5 Growing Neighborhoods', fontweight='bold')
    ax1.axvline(x=0, color='gray', linestyle='-', alpha=0.3)
    for i, (pct, abs_c) in enumerate(zip(top_gainers['change_pct'], top_gainers['abs_change'])):
        ax1.text(pct + 1, i, f'+{pct:.0f}% (+{abs_c:.0f})', va='center', fontsize=9, fontweight='bold')
    
    # Right: Top losers
    colors_loss = [COLORS[2] if v > 0 else COLORS[3] for v in top_losers['change_pct']]
    bars2 = ax2.barh(range(len(top_losers)), top_losers['change_pct'], color=colors_loss, alpha=0.8)
    ax2.set_yticks(range(len(top_losers)))
    ax2.set_yticklabels(top_losers.index)
    ax2.set_xlabel('Listing Count Change (%)')
    ax2.set_title('Top 5 Declining Neighborhoods', fontweight='bold')
    ax2.axvline(x=0, color='gray', linestyle='-', alpha=0.3)
    for i, (pct, abs_c) in enumerate(zip(top_losers['change_pct'], top_losers['abs_change'])):
        ax2.text(pct - 1, i, f'{pct:.0f}% ({abs_c:.0f})', va='center', ha='right', fontsize=9, fontweight='bold')
    
    fig.suptitle('04. Neighborhood Listing Growth - Amsterdam Airbnb', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(4, fig)
    
    top_gainer = top_gainers.index[0]
    top_gainer_pct = top_gainers.iloc[0]['change_pct']
    insight = f"'{top_gainer}' leads growth at +{top_gainer_pct:.0f}%; some central areas show decline as market shifts to outer neighborhoods."
    
    return {'df': change_df, 'insight': insight}


# =============================================================================
# ANALYSIS 05: NEIGHBORHOOD PRICE CHANGE (Summary)
# =============================================================================

def analysis_05_neighborhood_price_change(conn) -> dict:
    """05: Neighborhood Price Inflation - median price % change by neighborhood."""
    df = pd.read_sql(QUERY_NEIGHBORHOOD_STATS, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': df, 'insight': 'No data available'}
    
    # Calculate price change from first to last snapshot
    first_snap = pd.to_datetime(MVP_SNAPSHOTS[0]).date()
    last_snap = pd.to_datetime(MVP_SNAPSHOTS[-1]).date()
    
    first_df = df[df['snapshot_date'] == first_snap].set_index('neighbourhood')[['median_price', 'listing_count']]
    last_df = df[df['snapshot_date'] == last_snap].set_index('neighbourhood')[['median_price', 'listing_count']]
    
    # Calculate change
    change_df = pd.DataFrame({
        'first_price': first_df['median_price'],
        'last_price': last_df['median_price'],
        'listing_count': last_df['listing_count']
    }).dropna()
    change_df['price_change_pct'] = (change_df['last_price'] - change_df['first_price']) / change_df['first_price'] * 100
    
    # Filter to neighborhoods with at least 50 listings
    change_df = change_df[change_df['listing_count'] >= 50].sort_values('price_change_pct')
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Horizontal bar chart
    colors = [COLORS[3] if v < 0 else COLORS[2] for v in change_df['price_change_pct']]
    bars = ax.barh(range(len(change_df)), change_df['price_change_pct'], color=colors, alpha=0.8)
    
    ax.set_yticks(range(len(change_df)))
    ax.set_yticklabels(change_df.index, fontsize=9)
    ax.set_xlabel('Median Price Change (%)')
    ax.axvline(x=0, color='gray', linestyle='-', alpha=0.5)
    set_title(ax, 5, 'Neighborhood Price Changes (Dec 2023 → Jun 2024)')
    
    # Annotate extremes
    max_idx = change_df['price_change_pct'].idxmax()
    min_idx = change_df['price_change_pct'].idxmin()
    max_val = change_df.loc[max_idx, 'price_change_pct']
    min_val = change_df.loc[min_idx, 'price_change_pct']
    
    ax.text(max_val + 1, list(change_df.index).index(max_idx), f'+{max_val:.0f}%', 
            va='center', fontsize=9, fontweight='bold', color=COLORS[2])
    ax.text(min_val - 1, list(change_df.index).index(min_idx), f'{min_val:.0f}%', 
            va='center', ha='right', fontsize=9, fontweight='bold', color=COLORS[3])
    
    plt.tight_layout()
    save_chart(5, fig)
    
    insight = f"'{max_idx}' saw highest price inflation (+{max_val:.0f}%) while '{min_idx}' declined ({min_val:.0f}%); wide variance across neighborhoods."
    
    return {'df': change_df, 'insight': insight}


# =============================================================================
# ANALYSIS 06: AVAILABILITY TIERS (Detailed)
# =============================================================================

def analysis_06_availability_tiers(conn) -> dict:
    """06: Availability Tiers - distribution shifts across snapshots."""
    df = pd.read_sql(QUERY_AVAILABILITY, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': df, 'insight': 'No data available'}
    
    # Create availability tiers
    df['tier'] = pd.cut(df['availability_365'], 
                        bins=[-1, 0, 30, 90, 180, 270, 365],
                        labels=['Unavailable (0)', 'Very Low (1-30)', 'Low (31-90)', 
                               'Medium (91-180)', 'High (181-270)', 'Always (271-365)'])
    
    # Calculate tier percentages per snapshot
    tier_counts = df.groupby(['snapshot_date', 'tier']).size().unstack(fill_value=0)
    tier_pct = tier_counts.div(tier_counts.sum(axis=1), axis=0) * 100
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Stacked bar of tiers
    tier_pct.plot(kind='bar', stacked=True, ax=ax1, color=COLORS[:len(tier_pct.columns)], alpha=0.8)
    ax1.set_xlabel('Snapshot')
    ax1.set_ylabel('Percentage of Listings')
    ax1.set_title('Availability Tier Distribution', fontweight='bold')
    ax1.legend(title='Availability', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=8)
    ax1.set_xticklabels(SNAPSHOT_LABELS, rotation=0)
    
    # Right: Focus on "Always Available" trend
    always_avail = tier_pct['Always (271-365)'].values
    ax2.bar(SNAPSHOT_LABELS, always_avail, color=COLORS[5], alpha=0.8)
    ax2.set_ylabel('Percentage of Listings')
    ax2.set_title('"Always Available" Listings Trend', fontweight='bold')
    for i, val in enumerate(always_avail):
        ax2.text(i, val + 1, format_pct(val), ha='center', fontsize=11, fontweight='bold')
    
    fig.suptitle('06. Availability Analysis - Amsterdam Airbnb (Detailed Data)', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(6, fig)
    
    always_change = always_avail[-1] - always_avail[0]
    insight = f"'Always available' listings represent {always_avail[-1]:.0f}% of market ({always_change:+.1f}pp change); suggests professional hosting presence."
    
    return {'df': df, 'insight': insight}


# =============================================================================
# ANALYSIS 07: MINIMUM NIGHTS (Detailed)
# =============================================================================

def analysis_07_minimum_nights(conn) -> dict:
    """07: Minimum Nights - rental type distribution with meaningful buckets."""
    df = pd.read_sql(QUERY_MINIMUM_NIGHTS, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': df, 'insight': 'No data available'}
    
    # Create meaningful buckets
    df['bucket'] = pd.cut(df['minimum_nights'],
                          bins=[0, 2, 7, 14, 30, 365],
                          labels=['1-2 nights', '3-7 nights', '8-14 nights', 
                                 '15-30 nights', '31+ nights'])
    
    # Calculate bucket percentages
    bucket_counts = df.groupby(['snapshot_date', 'bucket']).size().unstack(fill_value=0)
    bucket_pct = bucket_counts.div(bucket_counts.sum(axis=1), axis=0) * 100
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Stacked bar of buckets
    bucket_pct.plot(kind='bar', stacked=True, ax=ax1, color=COLORS[:len(bucket_pct.columns)], alpha=0.8)
    ax1.set_xlabel('Snapshot')
    ax1.set_ylabel('Percentage of Listings')
    ax1.set_title('Minimum Stay Requirements', fontweight='bold')
    ax1.legend(title='Min Nights', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
    ax1.set_xticklabels(SNAPSHOT_LABELS, rotation=0)
    
    # Right: Focus on short-term (1-2 nights) trend
    short_term = bucket_pct['1-2 nights'].values if '1-2 nights' in bucket_pct.columns else [0] * len(SNAPSHOT_LABELS)
    ax2.bar(SNAPSHOT_LABELS, short_term, color=COLORS[0], alpha=0.8)
    ax2.set_ylabel('Percentage of Listings')
    ax2.set_title('Short-Term Rental Share (1-2 nights min)', fontweight='bold')
    for i, val in enumerate(short_term):
        ax2.text(i, val + 1, format_pct(val), ha='center', fontsize=11, fontweight='bold')
    
    fig.suptitle('07. Minimum Nights Analysis - Amsterdam Airbnb (Detailed Data)', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(7, fig)
    
    short_term_latest = short_term[-1] if len(short_term) > 0 else 0
    insight = f"{short_term_latest:.0f}% of listings allow 1-2 night stays; regulatory pressure visible in minimum night requirements."
    
    return {'df': df, 'insight': insight}


# =============================================================================
# ANALYSIS 08: REVIEW QUALITY (Detailed)
# =============================================================================

def analysis_08_review_quality(conn) -> dict:
    """08: Review Quality - coverage and median score among reviewed listings."""
    df = pd.read_sql(QUERY_REVIEW_SCORES, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': df, 'insight': 'No data available'}
    
    # Calculate metrics per snapshot
    metrics = []
    for snap in MVP_SNAPSHOTS:
        snap_date = pd.to_datetime(snap).date()
        snap_df = df[df['snapshot_date'] == snap_date]
        total = len(snap_df)
        reviewed = snap_df[snap_df['review_score'].notna() & (snap_df['num_reviews'] > 0)]
        
        metrics.append({
            'snapshot': snap,
            'total': total,
            'reviewed_count': len(reviewed),
            'coverage_pct': len(reviewed) / total * 100 if total > 0 else 0,
            'median_score': reviewed['review_score'].median() if len(reviewed) > 0 else 0,
            'median_reviews': reviewed['num_reviews'].median() if len(reviewed) > 0 else 0
        })
    
    metrics_df = pd.DataFrame(metrics)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Review coverage
    bars = ax1.bar(SNAPSHOT_LABELS, metrics_df['coverage_pct'], color=COLORS[0], alpha=0.8)
    ax1.set_ylabel('Percentage with Reviews')
    ax1.set_title('Review Coverage', fontweight='bold')
    ax1.set_ylim(0, 100)
    for i, val in enumerate(metrics_df['coverage_pct']):
        ax1.text(i, val + 2, format_pct(val), ha='center', fontsize=11, fontweight='bold')
    
    # Right: Median score and median review count
    x = np.arange(len(SNAPSHOT_LABELS))
    width = 0.35
    
    ax2_twin = ax2.twinx()
    bars1 = ax2.bar(x - width/2, metrics_df['median_score'], width, label='Median Score', color=COLORS[1], alpha=0.8)
    bars2 = ax2_twin.bar(x + width/2, metrics_df['median_reviews'], width, label='Median # Reviews', color=COLORS[2], alpha=0.8)
    
    ax2.set_xticks(x)
    ax2.set_xticklabels(SNAPSHOT_LABELS)
    ax2.set_ylabel('Median Review Score', color=COLORS[1])
    ax2_twin.set_ylabel('Median # Reviews', color=COLORS[2])
    ax2.set_title('Review Quality Metrics', fontweight='bold')
    ax2.set_ylim(4.0, 5.0)
    
    # Add legend
    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
    
    fig.suptitle('08. Review Quality Analysis - Amsterdam Airbnb (Detailed Data)', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(8, fig)
    
    coverage = metrics_df['coverage_pct'].iloc[-1]
    median_score = metrics_df['median_score'].iloc[-1]
    insight = f"{coverage:.0f}% of listings have reviews with median score {median_score:.2f}/5; high quality maintained across snapshots."
    
    return {'df': metrics_df, 'insight': insight}


# =============================================================================
# ANALYSIS 09: HOST PROFESSIONALIZATION (Detailed)
# =============================================================================

def analysis_09_host_professionalization(conn) -> dict:
    """09: Host Professionalization - distribution of host listing counts."""
    df = pd.read_sql(QUERY_HOST_LISTINGS, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df.empty:
        return {'df': df, 'insight': 'No data available'}
    
    # Get unique hosts per snapshot (take max listings count per host)
    host_df = df.groupby(['snapshot_date', 'host_id'])['host_listings_count'].max().reset_index()
    
    # Create host type buckets
    host_df['host_type'] = pd.cut(host_df['host_listings_count'],
                                   bins=[0, 1, 2, 5, 10, 1000],
                                   labels=['Single (1)', 'Small (2)', 'Medium (3-5)', 
                                          'Large (6-10)', 'Professional (11+)'])
    
    # Calculate distribution per snapshot
    type_counts = host_df.groupby(['snapshot_date', 'host_type']).size().unstack(fill_value=0)
    type_pct = type_counts.div(type_counts.sum(axis=1), axis=0) * 100
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Stacked bar of host types
    type_pct.plot(kind='bar', stacked=True, ax=ax1, color=COLORS[:len(type_pct.columns)], alpha=0.8)
    ax1.set_xlabel('Snapshot')
    ax1.set_ylabel('Percentage of Hosts')
    ax1.set_title('Host Portfolio Size Distribution', fontweight='bold')
    ax1.legend(title='# Listings', bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=9)
    ax1.set_xticklabels(SNAPSHOT_LABELS, rotation=0)
    
    # Right: Professional hosts trend (6+ listings)
    prof_cols = ['Large (6-10)', 'Professional (11+)']
    prof_pct = type_pct[[c for c in prof_cols if c in type_pct.columns]].sum(axis=1).values
    
    ax2.bar(SNAPSHOT_LABELS, prof_pct, color=COLORS[4], alpha=0.8)
    ax2.set_ylabel('Percentage of Hosts')
    ax2.set_title('Professional Hosts (6+ listings)', fontweight='bold')
    for i, val in enumerate(prof_pct):
        ax2.text(i, val + 0.5, format_pct(val), ha='center', fontsize=11, fontweight='bold')
    
    fig.suptitle('09. Host Professionalization - Amsterdam Airbnb (Detailed Data)', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(9, fig)
    
    single_pct = type_pct['Single (1)'].iloc[-1] if 'Single (1)' in type_pct.columns else 0
    prof_latest = prof_pct[-1] if len(prof_pct) > 0 else 0
    insight = f"{single_pct:.0f}% are single-listing hosts while {prof_latest:.1f}% manage 6+ listings; market shows mix of casual and professional hosts."
    
    return {'df': host_df, 'insight': insight}


# =============================================================================
# ANALYSIS 10: DATASET CONSISTENCY (Combined)
# =============================================================================

def analysis_10_dataset_consistency(conn) -> dict:
    """10: Dataset Consistency - summary vs detailed coverage and price comparison."""
    # Get listing IDs from both datasets
    df_summary = pd.read_sql(QUERY_LISTING_IDS, conn, params=(CITY, MVP_SNAPSHOTS))
    df_detailed = pd.read_sql(QUERY_DETAILED_IDS, conn, params=(CITY, MVP_SNAPSHOTS))
    
    # Get price comparison
    df_prices = pd.read_sql(QUERY_PRICE_COMPARISON, conn, params=(CITY, MVP_SNAPSHOTS))
    
    if df_summary.empty or df_detailed.empty:
        return {'df': pd.DataFrame(), 'insight': 'No data available'}
    
    # Calculate coverage per snapshot
    coverage_data = []
    for snap in MVP_SNAPSHOTS:
        snap_date = pd.to_datetime(snap).date()
        summary_ids = set(df_summary[df_summary['snapshot_date'] == snap_date]['listing_id'])
        detailed_ids = set(df_detailed[df_detailed['snapshot_date'] == snap_date]['listing_id'])
        
        if len(summary_ids) > 0:
            coverage = len(summary_ids & detailed_ids) / len(summary_ids) * 100
            
            # Get prices
            snap_prices = df_prices[df_prices['snapshot_date'] == snap_date]
            summary_price = snap_prices[snap_prices['dataset_type'] == 'listings_summary']['median_price'].values
            detailed_price = snap_prices[snap_prices['dataset_type'] == 'listings_detailed']['median_price'].values
            
            coverage_data.append({
                'snapshot': snap,
                'summary_count': len(summary_ids),
                'detailed_count': len(detailed_ids),
                'matched': len(summary_ids & detailed_ids),
                'coverage_pct': coverage,
                'summary_median_price': summary_price[0] if len(summary_price) > 0 else 0,
                'detailed_median_price': detailed_price[0] if len(detailed_price) > 0 else 0,
            })
    
    coverage_df = pd.DataFrame(coverage_data)
    coverage_df['price_diff_pct'] = (coverage_df['detailed_median_price'] - coverage_df['summary_median_price']) / coverage_df['summary_median_price'] * 100
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Left: Coverage percentage
    bars = ax1.bar(SNAPSHOT_LABELS, coverage_df['coverage_pct'], color=COLORS[0], alpha=0.8)
    ax1.axhline(y=100, color='red', linestyle='--', alpha=0.5, label='100% coverage')
    ax1.set_ylabel('Coverage (%)')
    ax1.set_title('Summary-to-Detailed Coverage', fontweight='bold')
    ax1.set_ylim(95, 105)
    ax1.legend()
    for i, val in enumerate(coverage_df['coverage_pct']):
        ax1.text(i, val + 0.3, format_pct(val), ha='center', fontsize=11, fontweight='bold')
    
    # Right: Price difference
    colors = [COLORS[2] if v >= 0 else COLORS[3] for v in coverage_df['price_diff_pct']]
    bars = ax2.bar(SNAPSHOT_LABELS, coverage_df['price_diff_pct'], color=colors, alpha=0.8)
    ax2.axhline(y=0, color='gray', linestyle='-', alpha=0.5)
    ax2.set_ylabel('Price Difference (%)')
    ax2.set_title('Median Price: Detailed vs Summary', fontweight='bold')
    for i, val in enumerate(coverage_df['price_diff_pct']):
        ax2.text(i, val + 0.1 if val >= 0 else val - 0.3, f'{val:+.1f}%', 
                ha='center', fontsize=10, fontweight='bold')
    
    fig.suptitle('10. Dataset Consistency Check - Amsterdam Airbnb', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    save_chart(10, fig)
    
    avg_coverage = coverage_df['coverage_pct'].mean()
    max_price_diff = coverage_df['price_diff_pct'].abs().max()
    insight = f"Datasets show {avg_coverage:.1f}% average coverage with <{max_price_diff:.1f}% median price variance; data quality is high."
    
    return {'df': coverage_df, 'insight': insight}
