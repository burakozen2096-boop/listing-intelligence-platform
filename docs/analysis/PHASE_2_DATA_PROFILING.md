# Phase 2: Data Profiling

> **Purpose**: Understand the data before analyzing it.  
> **Status**: 🟡 In Progress  
> **Last Updated**: 2026-01-27

---

## Data Source Overview

### InsideAirbnb Listings Summary

| Attribute | Value |
|-----------|-------|
| **Source** | InsideAirbnb (insideairbnb.com) |
| **Dataset** | `listings.csv` (summary version) |
| **License** | CC0 (Public Domain) |
| **Update Frequency** | ~4 snapshots per city per year |
| **Current Fixture** | Amsterdam 2024-09-14 (12 rows) |

---

## Schema Analysis

### Available Columns (16 total)

| Column | Type | Description | Analysis Potential |
|--------|------|-------------|-------------------|
| `id` | integer | Listing unique identifier | Primary key, dedup |
| `name` | string | Listing title | Text analysis (future) |
| `host_id` | integer | Host identifier | Host concentration |
| `neighbourhood` | string | Neighborhood name | Geographic analysis |
| `latitude` | float | Latitude coordinate | Mapping (future) |
| `longitude` | float | Longitude coordinate | Mapping (future) |
| `room_type` | string | Type of room | Segmentation |
| `price` | integer | Nightly price (USD/EUR) | **Core metric** |
| `minimum_nights` | integer | Min stay requirement | Availability proxy |
| `number_of_reviews` | integer | Total reviews | Activity proxy |
| `last_review` | date | Most recent review date | Freshness indicator |
| `reviews_per_month` | float | Review velocity | Popularity metric |
| `calculated_host_listings_count` | integer | Host's total listings | Concentration metric |
| `availability_365` | integer | Days available/year | Availability proxy |
| `number_of_reviews_ltm` | integer | Reviews last 12 months | Recent activity |
| `license` | string | License number (if any) | Regulatory compliance |

### Column Categories

**Identifiers (2)**:
- `id`, `host_id`

**Location (3)**:
- `neighbourhood`, `latitude`, `longitude`

**Property (2)**:
- `name`, `room_type`

**Pricing (2)**:
- `price`, `minimum_nights`

**Activity Metrics (5)**:
- `number_of_reviews`, `last_review`, `reviews_per_month`
- `number_of_reviews_ltm`, `availability_365`

**Host Metrics (1)**:
- `calculated_host_listings_count`

**Regulatory (1)**:
- `license`

---

## Fixture Data Profile (Amsterdam 2024-09-14)

### Basic Statistics

| Metric | Value |
|--------|-------|
| Total Listings | 12 |
| Unique Hosts | 12 |
| Neighborhoods | 9 |
| Room Types | 3 |

### Price Distribution

| Statistic | Value (€/night) |
|-----------|-----------------|
| Min | 35 |
| Max | 350 |
| Mean | 147.08 |
| Median | 145 |
| Std Dev | ~85 |

**Observations**:
- Wide price range (10x difference min to max)
- Median close to mean suggests roughly symmetric distribution
- Outlier: "Luxury Penthouse" at €350

### Room Type Breakdown

| Room Type | Count | % | Avg Price |
|-----------|-------|---|-----------|
| Entire home/apt | 8 | 67% | €178 |
| Private room | 3 | 25% | €68 |
| Shared room | 1 | 8% | €35 |

**Observations**:
- Entire homes dominate (typical for Airbnb)
- Clear price stratification by room type
- Shared rooms are rare (only 1 in sample)

### Neighborhood Distribution

| Neighborhood | Count | Avg Price |
|--------------|-------|-----------|
| Centrum-West | 4 | €151 |
| Centrum-Oost | 2 | €80 |
| Others | 6 | various |

**Observations**:
- Central neighborhoods have more listings
- Fixture shows good neighborhood diversity

### Availability Patterns

| Metric | Value |
|--------|-------|
| Avg availability_365 | 205 days |
| Min | 60 days |
| Max | 365 days |

**Observations**:
- Most listings have significant availability
- One listing (Family Home) has low availability (60 days) - possible primary residence
- One listing (Hostel Bed) available 365 days - commercial operation

### Host Concentration

| Listings per Host | Count | % |
|-------------------|-------|---|
| 1 listing | 10 | 83% |
| 2 listings | 1 | 8% |
| 5 listings | 1 | 8% |

**Observations**:
- Most hosts have single listing (individual hosts)
- One commercial operator with 5 listings (Hostel)
- Good for demonstrating concentration analysis

---

## Data Quality Assessment

### Completeness

| Column | Null Rate | Notes |
|--------|-----------|-------|
| id | 0% | Complete |
| name | 0% | Complete |
| host_id | 0% | Complete |
| neighbourhood | 0% | Complete |
| latitude | 0% | Complete |
| longitude | 0% | Complete |
| room_type | 0% | Complete |
| price | 0% | Complete |
| minimum_nights | 0% | Complete |
| number_of_reviews | 0% | Complete |
| last_review | 0% | Complete (in fixture) |
| reviews_per_month | 0% | Complete (in fixture) |
| calculated_host_listings_count | 0% | Complete |
| availability_365 | 0% | Complete |
| number_of_reviews_ltm | 0% | Complete |
| license | 100% | All empty (expected for many cities) |

**Assessment**: High data quality, only `license` column has missing values.

### Data Type Validation

| Column | Expected | Actual | Valid |
|--------|----------|--------|-------|
| price | numeric | numeric | ✅ |
| latitude | float | float | ✅ |
| longitude | float | float | ✅ |
| minimum_nights | integer | integer | ✅ |
| number_of_reviews | integer | integer | ✅ |
| availability_365 | integer (0-365) | integer (60-365) | ✅ |

**Assessment**: All numeric fields are properly typed.

### Outlier Detection

| Column | Potential Outliers | Notes |
|--------|-------------------|-------|
| price | €350 (2.5x median) | Luxury segment, valid |
| minimum_nights | 5 (max) | Family home, valid |
| calculated_host_listings_count | 5 | Commercial operator, valid |
| availability_365 | 60 (low) | Part-time rental, valid |

**Assessment**: No invalid outliers detected. All extreme values have plausible explanations.

---

## What the Data CAN Answer

### Strong Analytical Potential

1. **Price Analysis**
   - Price distribution by city
   - Price by room type
   - Price by neighborhood
   - Price variance and outliers

2. **Market Structure**
   - Room type distribution
   - Host concentration (multi-listing hosts)
   - Neighborhood density

3. **Activity Indicators**
   - Review counts as popularity proxy
   - Availability as commercialization proxy
   - Last review date as freshness indicator

4. **Cross-City Comparison** (with multi-city data)
   - Price differences across markets
   - Room type mix differences
   - Professional vs individual host ratios

### Moderate Analytical Potential

5. **Availability Patterns**
   - Days available as supply indicator
   - Minimum nights as policy indicator
   - Seasonal availability (with multiple snapshots)

6. **Host Behavior**
   - Single vs multi-listing hosts
   - Commercial operator identification
   - Host market share

---

## What the Data CANNOT Answer

### Limitations

1. **Actual Bookings**
   - No booking data (only availability)
   - Cannot calculate occupancy rate
   - Cannot determine revenue

2. **Price Changes Over Time**
   - Single snapshot = no trend analysis
   - Need multiple snapshots for SCD2 value
   - Current fixture has 1 snapshot

3. **Guest Satisfaction**
   - Review counts ≠ quality
   - No review text or ratings
   - No sentiment analysis possible

4. **Property Details**
   - No bedroom/bathroom counts
   - No amenities list
   - No photos or descriptions

5. **Real-Time Availability**
   - `availability_365` is a snapshot
   - Not actual calendar availability
   - No booking calendar data (Phase 4)

6. **Seasonal Patterns**
   - Single snapshot = no seasonality
   - Need 4+ snapshots per city
   - Current fixture insufficient

---

## Recommendations for Analysis

### Immediate (Slice 2.3)

1. **Cross-city price comparison** ✅ (once multi-city data loaded)
2. **Room type distribution and pricing** ✅
3. **Host concentration metrics** ✅
4. **Neighborhood price heatmap** ✅ (geographic)

### Deferred (need more data)

5. **Trend analysis** → Needs multiple snapshots
6. **Seasonality** → Needs 4+ snapshots per city
7. **Occupancy metrics** → Needs calendar data (Phase 4)
8. **Review sentiment** → Needs NLP (Phase 5)

---

## Next Steps

1. **Load multi-city data** → Amsterdam, London, Barcelona, Paris, Rome
2. **Create analysis plan** → `PHASE_2_ANALYSIS_PLAN.md`
3. **Execute SQL analyses** → Slice 2.3
4. **Generate visualizations** → Slice 2.4

---

## Appendix: Sample Data

```csv
id,name,host_id,neighbourhood,room_type,price,availability_365
1001,"Cozy Canal View Studio",5001,"Centrum-West","Entire home/apt",150,180
1002,"Modern Jordaan Apartment",5002,"Centrum-West","Entire home/apt",175,220
1003,"Charming Room in De Pijp",5003,"De Pijp","Private room",65,300
1004,"Luxury Penthouse Vondelpark",5004,"Oud-West","Entire home/apt",350,90
1005,"Budget Friendly Hostel Bed",5005,"Centrum-Oost","Shared room",35,365
```

---

## Version History

| Date | Changes |
|------|---------|
| 2026-01-27 | Initial profiling based on Amsterdam fixture |
