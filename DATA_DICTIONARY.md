# Data Dictionary (v0.1.0)

This dictionary describes all metrics currently implemented in the Foodshed App.  
All metrics use a standardized long-format schema:

- state_name
- state_alpha
- county_name
- county_ansi
- year
- metric_id
- metric_label
- part
- is_derived (boolean)
- unit
- value_raw (formatted string)
- value_numeric (float or None)
- source ("quickstats" or "derived")
- commodity_group (Production Profile only)

---

## PART 1 — FARM OPERATIONS

### farm_num_operations
- **Label:** Number of farm operations  
- **Unit:** farms  
- **Source:** QuickStats  
- **Definition:** Total number of agricultural operations in a county for the census year.

### farm_acres_operated
- **Label:** Acres operated  
- **Unit:** acres  
- **Source:** QuickStats  
- **Definition:** Total acres operated by those farms.

### farm_area_per_operation
- **Label:** Acres per operation  
- **Unit:** acres / operation  
- **Source:** QuickStats  
- **Definition:** Average acreage per farm operation.

---

## PART 2 — LAND USE (Base for future version)

*Not yet fully mapped; no values returned in v0.1.0*

### land_in_farms_acres
### land_cropland_acres
### land_pastureland_acres
### land_woodland_acres

Derived metrics (placeholder for future):
- pct_land_cropland
- pct_land_pastureland
- pct_land_woodland

---

## PART 3 — SALES

### sales_crop_totals
- **Label:** Crop totals – sales  
- **Unit:** USD  
- **Source:** QuickStats  
- **Definition:** Total crop sales, measured in whole dollars.

### sales_animal_totals
- **Label:** Livestock totals – sales  
- **Unit:** USD  
- **Source:** QuickStats  
- **Definition:** Total livestock-related sales including animal products.  
  Uses canonical series:  
  `ANIMAL TOTALS, INCL PRODUCTS - SALES, MEASURED IN $`

### sales_total_crops_animals
- **Label:** Total sales (crops + livestock)  
- **Unit:** USD  
- **Source:** Derived  
- **Definition:** Sum of crop and livestock sales.

### pct_sales_crops
- **Label:** % of sales from crops  
- **Unit:** percent  
- **Source:** Derived  
- **Definition:** `crop_sales / total_sales * 100`

### pct_sales_animals
- **Label:** % of sales from livestock  
- **Unit:** percent  
- **Source:** Derived  
- **Definition:** `livestock_sales / total_sales * 100`

---

## PART 4 — AGRICULTURAL PRODUCTS SOLD (Derived)

### sales_ag_products_total
- **Label:** Ag products sold – total (crops + livestock)  
- **Unit:** USD  
- **Source:** Derived  
- **Definition:** Mirrors USDA County Profile totals.  
  `sales_crop_totals + sales_animal_totals`

### avg_sales_per_farm
- **Label:** Average sales per farm  
- **Unit:** USD / farm  
- **Source:** Derived  
- **Definition:** `(sales_ag_products_total / farm_num_operations)`

---

## FOODShed PRODUCTION PROFILE (Table 2)

### sales_by_group
- **Label:** Value of sales by commodity group  
- **Part:** commodity_group  
- **Unit:** USD  
- **Source:** QuickStats  
- **Definition:** Aggregated sales by NASS commodity group (`group_desc`), requiring:
  - `sector_desc` in {CROPS, ANIMALS & PRODUCTS}
  - `statisticcat_desc = SALES`
  - `unit_desc = $`
  - `domain_desc = TOTAL`

### commodity_group
- **Label:** Commodity group name  
- **Values examples:**  
  - FIELD CROPS  
  - VEGETABLES  
  - FRUIT & TREE NUTS  
  - ANIMAL TOTALS  
  - NURSERY & GREENHOUSE  
- **Definition:** NASS-defined production grouping.

