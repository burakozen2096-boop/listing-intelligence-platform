# Phase 2: Visualization Strategy

> **Purpose**: Define chart types and styling for reproducible visualizations.  
> **Status**: 🟡 In Progress  
> **Last Updated**: 2026-01-27  
> **Prerequisite**: `PHASE_2_ANALYSIS_PLAN.md`

---

## Visualization Philosophy

### Guiding Principles

1. **Clarity over beauty** - Charts explain, not decorate
2. **Reproducibility** - All charts generated from code
3. **Consistency** - Uniform styling across analyses
4. **Accessibility** - Colorblind-friendly palettes

### What We DON'T Do

- ❌ Interactive dashboards
- ❌ Web applications
- ❌ Real-time updates
- ❌ Over-styled graphics

---

## Technology Stack

| Component | Tool | Rationale |
|-----------|------|-----------|
| **Charting** | matplotlib + seaborn | Standard, reproducible |
| **Output Format** | PNG (300 DPI) | High quality, portable |
| **Color Palette** | seaborn "colorblind" | Accessible |
| **Font** | DejaVu Sans | Cross-platform |

---

## Chart Specifications

### V1: Price by Room Type (Bar Chart)

**For Analysis**: A1

| Attribute | Value |
|-----------|-------|
| **Type** | Horizontal bar chart |
| **X-axis** | Average price (€) |
| **Y-axis** | Room type |
| **Color** | Single color (blue) |
| **Annotations** | Price value on each bar |
| **Size** | 10" × 6" |

**Code Template**:
```python
import matplotlib.pyplot as plt
import seaborn as sns

fig, ax = plt.subplots(figsize=(10, 6))
sns.barplot(data=df, x='avg_price', y='room_type', ax=ax, color='steelblue')
ax.set_xlabel('Average Price (€/night)')
ax.set_ylabel('Room Type')
ax.set_title('Average Price by Room Type - Amsterdam')
for i, v in enumerate(df['avg_price']):
    ax.text(v + 5, i, f'€{v:.0f}', va='center')
plt.tight_layout()
plt.savefig('reports/charts/price_by_room_type.png', dpi=300)
```

---

### V2: Neighborhood Prices (Horizontal Bar Chart)

**For Analysis**: A2

| Attribute | Value |
|-----------|-------|
| **Type** | Horizontal bar chart |
| **X-axis** | Average price (€) |
| **Y-axis** | Neighborhood (sorted by price) |
| **Color** | Gradient (price-based) |
| **Size** | 10" × 8" |

**Code Template**:
```python
fig, ax = plt.subplots(figsize=(10, 8))
colors = sns.color_palette("YlOrRd", n_colors=len(df))
sns.barplot(data=df.sort_values('avg_price'), x='avg_price', y='neighbourhood', 
            ax=ax, palette=colors)
ax.set_xlabel('Average Price (€/night)')
ax.set_ylabel('Neighborhood')
ax.set_title('Average Price by Neighborhood - Amsterdam')
plt.tight_layout()
plt.savefig('reports/charts/neighborhood_prices.png', dpi=300)
```

---

### V3: Host Concentration (Pie Chart)

**For Analysis**: A3

| Attribute | Value |
|-----------|-------|
| **Type** | Pie chart |
| **Segments** | Host listing buckets |
| **Labels** | Bucket name + percentage |
| **Colors** | Categorical palette |
| **Size** | 8" × 8" |

**Code Template**:
```python
fig, ax = plt.subplots(figsize=(8, 8))
colors = sns.color_palette("Set2", n_colors=len(df))
ax.pie(df['listing_count'], labels=df['host_bucket'], autopct='%1.1f%%',
       colors=colors, startangle=90)
ax.set_title('Market Share by Host Type - Amsterdam')
plt.tight_layout()
plt.savefig('reports/charts/host_concentration.png', dpi=300)
```

---

### V4: Availability Distribution (Stacked Bar)

**For Analysis**: A4

| Attribute | Value |
|-----------|-------|
| **Type** | Horizontal stacked bar |
| **X-axis** | Percentage of listings |
| **Y-axis** | Single bar (city) |
| **Segments** | Availability buckets |
| **Colors** | Sequential (low→high availability) |
| **Size** | 10" × 4" |

**Code Template**:
```python
fig, ax = plt.subplots(figsize=(10, 4))
# Stacked bar implementation
ax.set_xlabel('Percentage of Listings')
ax.set_title('Listing Availability Distribution - Amsterdam')
ax.legend(title='Availability')
plt.tight_layout()
plt.savefig('reports/charts/availability_distribution.png', dpi=300)
```

---

### V5: Cross-City Price Comparison (Bar Chart)

**For Analysis**: A5 (Multi-city required)

| Attribute | Value |
|-----------|-------|
| **Type** | Vertical bar chart |
| **X-axis** | City |
| **Y-axis** | Average price (€) |
| **Annotations** | Price index (100 = average) |
| **Colors** | Single color |
| **Size** | 10" × 6" |

**Status**: ⚪ BLOCKED (need multi-city data)

---

### V6: Room Type Mix by City (Grouped Bar)

**For Analysis**: A6 (Multi-city required)

| Attribute | Value |
|-----------|-------|
| **Type** | Grouped bar chart |
| **X-axis** | City |
| **Y-axis** | Percentage |
| **Groups** | Room type |
| **Colors** | Categorical (by room type) |
| **Size** | 12" × 6" |

**Status**: ⚪ BLOCKED (need multi-city data)

---

## Output Directory Structure

```
reports/
├── charts/
│   ├── price_by_room_type.png
│   ├── neighborhood_prices.png
│   ├── host_concentration.png
│   ├── availability_distribution.png
│   ├── cross_city_prices.png      (pending)
│   └── room_type_mix.png          (pending)
├── analysis/
│   ├── amsterdam_market_report.md
│   └── cross_city_comparison.md   (pending)
└── sql/
    ├── a1_price_by_room_type.sql
    ├── a2_neighborhood_prices.sql
    ├── a3_host_concentration.sql
    └── a4_availability_distribution.sql
```

---

## Styling Guidelines

### Colors

```python
# Primary palette (colorblind-safe)
COLORS = {
    'primary': '#1f77b4',      # Blue
    'secondary': '#ff7f0e',    # Orange
    'tertiary': '#2ca02c',     # Green
    'quaternary': '#d62728',   # Red
    'background': '#ffffff',   # White
    'grid': '#e0e0e0',         # Light gray
}

# Room type colors
ROOM_TYPE_COLORS = {
    'Entire home/apt': '#1f77b4',
    'Private room': '#ff7f0e',
    'Shared room': '#2ca02c',
}
```

### Typography

```python
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 12,
    'axes.titlesize': 14,
    'axes.labelsize': 12,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
})
```

### Grid and Axes

```python
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.grid(axis='x', alpha=0.3)
```

---

## Narrative Report Template

Each analysis produces a markdown report:

```markdown
# [Analysis Title]

## Key Findings

1. **Finding 1**: Brief description
2. **Finding 2**: Brief description

## Chart

![Chart Title](../charts/chart_name.png)

## Data Table

| Column 1 | Column 2 | Column 3 |
|----------|----------|----------|
| value    | value    | value    |

## Interpretation

[2-3 sentences explaining what the data shows]

## Limitations

- Limitation 1
- Limitation 2
```

---

## Execution Checklist

### Slice 2.4 Tasks

- [ ] Create `reports/` directory structure
- [ ] Set up matplotlib styling config
- [ ] Generate V1: Price by Room Type
- [ ] Generate V2: Neighborhood Prices
- [ ] Generate V3: Host Concentration
- [ ] Generate V4: Availability Distribution
- [ ] Write narrative reports
- [ ] Embed charts in narratives

### Post Multi-City Load

- [ ] Generate V5: Cross-City Prices
- [ ] Generate V6: Room Type Mix
- [ ] Write cross-city comparison report

---

## Version History

| Date | Changes |
|------|---------|
| 2026-01-27 | Initial visualization strategy |
