# Phase 2: Analysis Plan

> **Purpose**: Define analyses with justification based on data reality.  
> **Status**: 🟡 In Progress  
> **Last Updated**: 2026-01-27  
> **Prerequisite**: `PHASE_2_DATA_PROFILING.md`

---

## Analysis Philosophy

### Guiding Principles

1. **Data-driven**: Only analyze what the data can support
2. **Justified**: Every metric has a clear purpose
3. **Reproducible**: All analyses are SQL-based and version-controlled
4. **Honest**: Acknowledge limitations explicitly

### MVP Constraint

Current data: **1 snapshot × 1 city (Amsterdam) × 12 listings**

This limits analysis scope but demonstrates the analytical framework.
Multi-city data loading is a prerequisite for cross-city comparisons.

---

## Planned Analyses

### A1: Price Distribution by Room Type

**Question**: How does price vary by room type?

| Attribute | Value |
|-----------|-------|
| **Grain** | room_type |
| **Metrics** | count, avg_price, median_price, min, max, std_dev |
| **Justification** | Room type is the primary price driver; demonstrates segmentation analysis |
| **Data Requirement** | Single snapshot sufficient |

**SQL Approach**:
```sql
SELECT 
    room_type,
    COUNT(*) as listing_count,
    ROUND(AVG(price), 2) as avg_price,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) as median_price,
    MIN(price) as min_price,
    MAX(price) as max_price
FROM mart.fct_listings_snapshot
WHERE city = 'amsterdam'
GROUP BY room_type
ORDER BY avg_price DESC;
```

**Expected Output**: Table + bar chart

---

### A2: Neighborhood Price Analysis

**Question**: Which neighborhoods command premium prices?

| Attribute | Value |
|-----------|-------|
| **Grain** | neighbourhood |
| **Metrics** | count, avg_price, price_rank |
| **Justification** | Location is second major price driver; geographic patterns |
| **Data Requirement** | Single snapshot sufficient |

**SQL Approach**:
```sql
SELECT 
    neighbourhood,
    COUNT(*) as listing_count,
    ROUND(AVG(price), 2) as avg_price,
    RANK() OVER (ORDER BY AVG(price) DESC) as price_rank
FROM mart.fct_listings_snapshot
WHERE city = 'amsterdam'
GROUP BY neighbourhood
HAVING COUNT(*) >= 1
ORDER BY avg_price DESC;
```

**Expected Output**: Table + horizontal bar chart

---

### A3: Host Concentration Analysis

**Question**: How concentrated is the market among multi-listing hosts?

| Attribute | Value |
|-----------|-------|
| **Grain** | host_listings_bucket |
| **Metrics** | host_count, listing_count, market_share_pct |
| **Justification** | Identifies professional vs individual hosts; market structure |
| **Data Requirement** | Single snapshot sufficient |

**SQL Approach**:
```sql
WITH host_buckets AS (
    SELECT 
        CASE 
            WHEN calculated_host_listings_count = 1 THEN '1 listing'
            WHEN calculated_host_listings_count BETWEEN 2 AND 4 THEN '2-4 listings'
            ELSE '5+ listings'
        END as host_bucket,
        COUNT(DISTINCT host_id) as host_count,
        COUNT(*) as listing_count
    FROM mart.fct_listings_snapshot
    WHERE city = 'amsterdam'
    GROUP BY 1
)
SELECT 
    host_bucket,
    host_count,
    listing_count,
    ROUND(100.0 * listing_count / SUM(listing_count) OVER (), 2) as market_share_pct
FROM host_buckets
ORDER BY listing_count DESC;
```

**Expected Output**: Table + pie chart

---

### A4: Availability Distribution

**Question**: What is the availability pattern across listings?

| Attribute | Value |
|-----------|-------|
| **Grain** | availability_bucket |
| **Metrics** | listing_count, avg_price, pct_of_total |
| **Justification** | Availability proxy for commercialization level |
| **Data Requirement** | Single snapshot sufficient |

**SQL Approach**:
```sql
SELECT 
    CASE 
        WHEN availability_365 < 90 THEN 'Low (<90 days)'
        WHEN availability_365 < 180 THEN 'Medium (90-179 days)'
        WHEN availability_365 < 270 THEN 'High (180-269 days)'
        ELSE 'Full-time (270+ days)'
    END as availability_bucket,
    COUNT(*) as listing_count,
    ROUND(AVG(price), 2) as avg_price,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) as pct_of_total
FROM mart.fct_listings_snapshot
WHERE city = 'amsterdam'
GROUP BY 1
ORDER BY MIN(availability_365);
```

**Expected Output**: Table + stacked bar chart

---

### A5: Cross-City Price Comparison (Multi-City Required)

**Question**: How do prices compare across European cities?

| Attribute | Value |
|-----------|-------|
| **Grain** | city |
| **Metrics** | listing_count, avg_price, median_price, price_index |
| **Justification** | Core value proposition of multi-city dataset |
| **Data Requirement** | **Multiple cities required** |

**SQL Approach**:
```sql
WITH city_stats AS (
    SELECT 
        city,
        COUNT(*) as listing_count,
        ROUND(AVG(price), 2) as avg_price,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY price) as median_price
    FROM mart.fct_listings_snapshot
    GROUP BY city
)
SELECT 
    city,
    listing_count,
    avg_price,
    median_price,
    ROUND(100.0 * avg_price / (SELECT AVG(avg_price) FROM city_stats), 1) as price_index
FROM city_stats
ORDER BY avg_price DESC;
```

**Expected Output**: Table + bar chart with price index

**Status**: ⚪ BLOCKED (need multi-city data)

---

### A6: Room Type Mix by City (Multi-City Required)

**Question**: Do cities have different accommodation mixes?

| Attribute | Value |
|-----------|-------|
| **Grain** | city × room_type |
| **Metrics** | listing_count, pct_of_city |
| **Justification** | Market structure comparison |
| **Data Requirement** | **Multiple cities required** |

**SQL Approach**:
```sql
SELECT 
    city,
    room_type,
    COUNT(*) as listing_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY city), 2) as pct_of_city
FROM mart.fct_listings_snapshot
GROUP BY city, room_type
ORDER BY city, listing_count DESC;
```

**Expected Output**: Grouped bar chart

**Status**: ⚪ BLOCKED (need multi-city data)

---

## Analysis Execution Order

### Phase 2.3a: Single-City Analyses (Amsterdam)

| Order | Analysis | Status |
|-------|----------|--------|
| 1 | A1: Price by Room Type | ⚪ Pending |
| 2 | A2: Neighborhood Prices | ⚪ Pending |
| 3 | A3: Host Concentration | ⚪ Pending |
| 4 | A4: Availability Distribution | ⚪ Pending |

### Phase 2.3b: Multi-City Analyses (After Data Load)

| Order | Analysis | Status |
|-------|----------|--------|
| 5 | A5: Cross-City Prices | ⚪ Blocked |
| 6 | A6: Room Type Mix | ⚪ Blocked |

---

## Data Loading Requirement

To unblock multi-city analyses, need to load:

| City | Snapshot Date | Status |
|------|---------------|--------|
| Amsterdam | 2024-09-14 | ✅ Fixture exists |
| London | TBD | ⚪ Need fixture |
| Barcelona | TBD | ⚪ Need fixture |
| Paris | TBD | ⚪ Need fixture |
| Rome | TBD | ⚪ Need fixture |

**Option A**: Load real InsideAirbnb data (full snapshots)  
**Option B**: Create synthetic fixtures (faster, CI-safe)

Recommendation: **Option B for MVP** (faster, demonstrates framework)

---

## Output Artifacts

Each analysis produces:

1. **SQL file** → `dbt_project/analyses/` or `reports/sql/`
2. **Results table** → `reports/analysis/tables/`
3. **Visualization** → `reports/analysis/charts/`
4. **Narrative** → `reports/analysis/narratives/`

---

## Success Criteria

### Slice 2.3 Complete When:

- [ ] A1-A4 SQL queries written and tested
- [ ] Results documented in markdown
- [ ] Narratives explain findings
- [ ] Limitations acknowledged

### Slice 2.4 Complete When:

- [ ] Charts generated for A1-A4
- [ ] Charts saved to `reports/charts/`
- [ ] Charts embedded in narratives

---

## Deferred Analyses (Post-MVP)

| Analysis | Why Deferred | Phase |
|----------|--------------|-------|
| Price trends over time | Need multiple snapshots | Phase 4 |
| Seasonality patterns | Need 4+ snapshots/city | Phase 4 |
| Occupancy rates | Need calendar data | Phase 4 |
| Review sentiment | Need NLP | Phase 5 |
| Price prediction | Need ML | Phase 5 |

---

## Version History

| Date | Changes |
|------|---------|
| 2026-01-27 | Initial analysis plan based on profiling |
