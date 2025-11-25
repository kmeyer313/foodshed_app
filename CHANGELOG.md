# Changelog

All notable changes to this project will be documented in this file.

This project adheres to semantic versioning (MAJOR.MINOR.PATCH).

---

## [0.1.0] – 2025-11-21
### Added
- Initial deploy of the **Foodshed Data App** to Streamlit Cloud.
- Framework for filtering by:
  - State
  - Multi-select counties
  - Multi-select census years (1997–2022)
  - Selectable data tables
- Full implementation of **Foodshed Farm Totals by County** (Table 1):
  - Farm Operations:
    - Number of operations
    - Acres operated
    - Acres per operation
  - Sales:
    - Crop sales
    - Livestock sales (using `ANIMAL TOTALS, INCL PRODUCTS - SALES`)
    - Total sales (derived)
    - % sales from crops (derived)
    - % sales from livestock (derived)
  - Ag Products Sold:
    - Now computed as **crops + livestock** (derived)
  - Average sales per farm (derived)

- Clean formatting for derived values (comma separated, no decimals).
- Display and grouping by “parts”:
  - `farm_operations`
  - `land_use` (placeholder for future)
  - `sales_type`
  - `ag_products`
- Deterministic **Today vs National** and **Trend vs Itself** summaries
  (with better USD formatting; removed KaTeX issues).
- DuckDB caching per-table with auto-creation of schema.
- Table registry architecture enabling additional tables.
- Foodshed Production Profile by County (Table 2) – *base implementation*.

### Fixed
- Lower/uppercase mismatch between user-provided county name and NASS API results.
- Summary formatting that previously triggered KaTeX interpretation.

### Known Issues
- Land Use mappings still incomplete.
- Production Profile needs validation for 2007/2002 across states.
- Summaries not yet implemented for Table 2.