# tables/foodshed_farm_totals.py

#Foodshed Farm Totals by County

# Important notes
# - v1 implements the parts we’re sure about:
#     - Farm Operations: number of operations, acres operated, area per operation.
#     - Sales by Type: crop totals sales, animal totals sales (+ total & % derived).
#     - Total Ag Products Sold: AG PRODUCTS SOLD – SALES, MEASURED IN $ (+ avg per farm derived).
# -  Land Use is not wired yet (we said we’d come back to that once we settle the exact series), but the design leaves room to add it cleanly later.


from __future__ import annotations
import logging
from typing import Dict, List

import pandas as pd

from quickstats_client import quickstats_get_rows
from .base_table import MetricDefinition, TableDefinition

logger = logging.getLogger(__name__)


table_id = "foodshed_farm_totals"
table_label = "Foodshed Farm Totals by County"


# --- Metric definitions -------------------------------------------------------

metrics: Dict[str, MetricDefinition] = {
    # Part 1: Farm Operations
    "farm_num_operations": MetricDefinition(
        metric_id="farm_num_operations",
        label="Number of farm operations",
        unit="operations",
        part="farm_operations",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "sector_desc": "ECONOMICS",
            "group_desc": "FARMS & LAND & ASSETS",
            "commodity_desc": "FARM OPERATIONS",
            "short_desc": "FARM OPERATIONS - NUMBER OF OPERATIONS",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),
    "farm_acres_operated": MetricDefinition(
        metric_id="farm_acres_operated",
        label="Farm operations - acres operated",
        unit="acres",
        part="farm_operations",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "sector_desc": "ECONOMICS",
            "group_desc": "FARMS & LAND & ASSETS",
            "commodity_desc": "FARM OPERATIONS",
            "short_desc": "FARM OPERATIONS - ACRES OPERATED",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),
    "farm_area_per_operation": MetricDefinition(
        metric_id="farm_area_per_operation",
        label="Farm operations - area operated per operation",
        unit="acres / operation",
        part="farm_operations",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            # "sector_desc": "ECONOMICS",
            # "group_desc": "FARMS & LAND & ASSETS",
            # "commodity_desc": "FARM OPERATIONS",
            "short_desc": "FARM OPERATIONS - AREA OPERATED, MEASURED IN ACRES / OPERATION",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),

    # Part 2: Land Use (Land in Farms + AG LAND categories)
    "land_in_farms_acres": MetricDefinition(
        metric_id="land_in_farms_acres",
        label="Land in farms - acres",
        unit="acres",
        part="land_use",
        is_derived=True,
        base_params=None,
    ),
    "land_cropland_acres": MetricDefinition(
        metric_id="land_cropland_acres",
        label="AG land - cropland acres",
        unit="acres",
        part="land_use",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "short_desc": "AG LAND, CROPLAND - ACRES",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),
    "land_pastureland_acres": MetricDefinition(
        metric_id="land_pastureland_acres",
        label="AG land - pastureland acres",
        unit="acres",
        part="land_use",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "short_desc": "AG LAND, PASTURELAND, (EXCL CROPLAND & WOODLAND) - ACRES",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),
    "land_woodland_acres": MetricDefinition(
        metric_id="land_woodland_acres",
        label="AG land - woodland acres",
        unit="acres",
        part="land_use",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "short_desc": "AG LAND, WOODLAND - ACRES",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),
    "land_other_acres": MetricDefinition(
        metric_id="land_other_acres",
        label="AG land - other acres",
        unit="acres",
        part="land_use",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "short_desc": "AG LAND, (EXCL CROPLAND & PASTURELAND & WOODLAND) - ACRES",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),


    # Land use derived metrics
    "pct_land_cropland": MetricDefinition(
        metric_id="pct_land_cropland",
        label="% of land in farms that is cropland",
        unit="percent",
        part="land_use",
        is_derived=True,
    ),
    "pct_land_pastureland": MetricDefinition(
        metric_id="pct_land_pastureland",
        label="% of land in farms that is pastureland",
        unit="percent",
        part="land_use",
        is_derived=True,
    ),
    "pct_land_woodland": MetricDefinition(
        metric_id="pct_land_woodland",
        label="% of land in farms that is woodland",
        unit="percent",
        part="land_use",
        is_derived=True,
    ),
    "pct_land_other": MetricDefinition(
        metric_id="pct_land_other",
        label="% of land in farms that is other",
        unit="percent",
        part="land_use",
        is_derived=True,
    ),

    # Part 3: Sales by Type
    "sales_crop_totals": MetricDefinition(
        metric_id="sales_crop_totals",
        label="Crop totals - sales",
        unit="$",
        part="sales_type",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "sector_desc": "CROPS",
            "group_desc": "CROP TOTALS",
            "commodity_desc": "CROP TOTALS",
            "short_desc": "CROP TOTALS - SALES, MEASURED IN $",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),
    "sales_animal_totals": MetricDefinition(
        metric_id="sales_animal_totals",
        label="Livestock totals - sales",
        unit="$",
        part="sales_type",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "sector_desc": "ANIMALS & PRODUCTS",
            "group_desc": "ANIMAL TOTALS",
            "commodity_desc": "ANIMAL TOTALS",
            "short_desc": "ANIMAL TOTALS, INCL PRODUCTS - SALES, MEASURED IN $",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),

    # Part 4: Total Ag Products Sold
    "sales_ag_products_total": MetricDefinition(
        metric_id="sales_ag_products_total",
        label="Market value of ag products sold",
        unit="$",
        part="ag_products",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "short_desc": "COMMODITY TOTALS - SALES, MEASURED IN $",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),


    # Derived metrics (no base_params)
    "sales_total_crops_animals": MetricDefinition(
        metric_id="sales_total_crops_animals",
        label="Total sales (crops + livestock)",
        unit="$",
        part="sales_type",
        is_derived=True,
    ),
    "pct_sales_crops": MetricDefinition(
        metric_id="pct_sales_crops",
        label="% of sales from crops",
        unit="percent",
        part="sales_type",
        is_derived=True,
    ),
    "pct_sales_animals": MetricDefinition(
        metric_id="pct_sales_animals",
        label="% of sales from livestock",
        unit="percent",
        part="sales_type",
        is_derived=True,
    ),
    "avg_sales_per_farm": MetricDefinition(
        metric_id="avg_sales_per_farm",
        label="Average sales per farm",
        unit="$ / operation",
        part="ag_products",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "short_desc": "COMMODITY TOTALS - SALES, MEASURED IN $ / OPERATION",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),
    "operations_with_sales": MetricDefinition(
        metric_id="operations_with_sales",
        label="Operations with sales",
        unit="operations",
        part="ag_products",
        is_derived=False,
        base_params={
            "source_desc": "CENSUS",
            "short_desc": "COMMODITY TOTALS - OPERATIONS WITH SALES",
            "domain_desc": "TOTAL",
            "agg_level_desc": "COUNTY",
        },
    ),

}


def _clean_value(raw: str) -> float | None:
    if raw is None:
        return None
    s = str(raw).strip().upper()
    # suppression or missing codes
    if s in {"(D)", "(Z)", "(NA)", "", "NONE"}:
        return None
    return float(s.replace(",", ""))


def fetch_and_build(
    state_name: str,
    counties: List[str],
    years: List[int],
) -> pd.DataFrame:
    """
    Implements TableDefinition.fetch_and_build for Foodshed Farm Totals.
    """
    all_rows: list[dict] = []

    for county in counties:
        for year in years:
            for metric in metrics.values():
                if metric.is_derived:
                    continue  # base metrics only in this pass

                params = {
                    **metric.base_params,
                    "state_name": state_name,
                    "county_name": county,
                    "year": str(year),
                }

                try:
                    rows = quickstats_get_rows(params)
                except Exception as e:
                    logger.error(
                        f"QuickStats error for {metric.metric_id}, "
                        f"{county}, {year}: {e}"
                    )
                    continue

                # Usually this will be exactly 1 row; if >1, we still capture them.
                for r in rows:
                    value_raw = r.get("Value")
                    value_numeric = _clean_value(value_raw)
                    all_rows.append(
                        {
                            "state_name": r.get("state_name"),
                            "state_alpha": r.get("state_alpha"),
                            "county_name": r.get("county_name"),
                            "county_ansi": r.get("county_ansi"),
                            "year": int(r.get("year")),
                            "metric_id": metric.metric_id,
                            "metric_label": metric.label,
                            "part": metric.part,
                            "is_derived": metric.is_derived,
                            "unit": metric.unit,
                            "value_raw": value_raw,
                            "value_numeric": value_numeric,
                            "source": "quickstats",
                        }
                    )

    df_base = pd.DataFrame(all_rows)

    # ------------------------------------------------------------------
    # Ensure we don't silently drop metrics when QuickStats returns no
    # rows (e.g., farm_area_per_operation in 1997).
    # For every (county, year) and every base metric, if there is no
    # row at all, add a placeholder: "no data available".
    # ------------------------------------------------------------------
    base_metric_ids = [
        m.metric_id
        for m in metrics.values()
        if (not m.is_derived) and m.metric_id != "farm_area_per_operation"
    ]

    loc_cols = ["state_name", "state_alpha", "county_name", "county_ansi", "year"]
    if not df_base.empty:
        combos = df_base[loc_cols].drop_duplicates()
    else:
        combos = pd.DataFrame(columns=loc_cols)

    placeholder_rows: list[dict] = []

    for _, loc in combos.iterrows():
        for metric_id in base_metric_ids:
            # Does this metric already have at least one row for this
            # county-year?
            mask = (
                (df_base["metric_id"] == metric_id)
                & (df_base["state_name"] == loc["state_name"])
                & (df_base["county_name"] == loc["county_name"])
                & (df_base["year"] == loc["year"])
            )
            if mask.any():
                continue

            m = metrics[metric_id]
            placeholder_rows.append(
                {
                    **loc.to_dict(),
                    "metric_id": m.metric_id,
                    "metric_label": m.label,
                    "part": m.part,
                    "is_derived": m.is_derived,
                    "unit": m.unit,
                    "value_raw": "no data available",
                    "value_numeric": None,
                    "source": "missing",
                }
            )

    if placeholder_rows:
        df_placeholders = pd.DataFrame(placeholder_rows)
        df_base = pd.concat([df_base, df_placeholders], ignore_index=True)

    if df_base.empty:
        return df_base

    # Now derive additional metrics
    df_derived = _compute_derived_metrics(df_base)

    return pd.concat([df_base, df_derived], ignore_index=True)


def _compute_derived_metrics(df_base: pd.DataFrame) -> pd.DataFrame:
    """
    Compute derived metrics:

      - Total sales (crops + livestock)
      - Ag products sold - total sales (crops + livestock)
      - % sales from crops, % sales from livestock
      - Avg sales per farm (total sales / operations)
      - Land in farms (alias for acres operated)
      - % of land in farms that is cropland / pastureland / woodland
    """
    if df_base.empty:
        return pd.DataFrame(columns=df_base.columns)

    # pivot to make life easier
    pivot = df_base.pivot_table(
        index=["state_name", "state_alpha", "county_name", "county_ansi", "year"],
        columns="metric_id",
        values="value_numeric",
        aggfunc="first",
    )

    pivot = pivot.reset_index()

    derived_rows: list[dict] = []

    for _, row in pivot.iterrows():
        key = {
            "state_name": row["state_name"],
            "state_alpha": row["state_alpha"],
            "county_name": row["county_name"],
            "county_ansi": row["county_ansi"],
            "year": int(row["year"]),
        }

        # Helper to add a derived row with pretty value_raw formatting
        def add(
            metric_id: str,
            value: float | None,
            msg_if_none: str | None = None,
            source: str = "derived",
        ):
            m = metrics[metric_id]

            if value is None:
                value_numeric = None
                value_raw = msg_if_none or "not available"
            else:
                value_numeric = value
                try:
                    value_raw = f"{value:,.0f}"
                except Exception:
                    value_raw = str(value)

            derived_rows.append(
                {
                    **key,
                    "metric_id": m.metric_id,
                    "metric_label": m.label,
                    "part": m.part,
                    "is_derived": True,
                    "unit": m.unit,
                    "value_raw": value_raw,
                    "value_numeric": value_numeric,
                    "source": source,
                }
            )

        num_ops      = row.get("farm_num_operations")
        acres_operated = row.get("farm_acres_operated")  # if you use it elsewhere
        crop_sales   = row.get("sales_crop_totals")
        animal_sales = row.get("sales_animal_totals")

                # --- Fallback for farm_area_per_operation ---------------------------
        #
        # If QuickStats did not return "FARM OPERATIONS - AREA OPERATED,
        # MEASURED IN ACRES / OPERATION" for this county/year (e.g., 1997),
        # try to derive it from acres_operated / number of operations.
        #
        existing_area_per_op = row.get("farm_area_per_operation")

        if pd.isna(existing_area_per_op):
            fallback_value = None
            msg = None

            if pd.notna(acres_operated) and pd.notna(num_ops) and num_ops > 0:
                fallback_value = acres_operated / num_ops
            else:
                msg = "not available (insufficient data to compute acres per operation)"

            add(
                "farm_area_per_operation",
                fallback_value,
                msg_if_none=msg,
                source="derived_fallback",
            )
        # If QuickStats DID return a value, we leave it alone and do not add a derived row.

        # --- Sales-related derived metrics -----------------------------------
        combined_components = None
        if pd.notna(crop_sales) and pd.notna(animal_sales):
            combined_components = crop_sales + animal_sales

        # 1) Total sales (crops + livestock) — derived
        if combined_components is not None:
            add("sales_total_crops_animals", combined_components)
        else:
            add(
                "sales_total_crops_animals",
                None,
                msg_if_none="not available (crop or livestock sales suppressed or missing)",
            )

        # 2) % sales from crops / livestock
        if (
            combined_components is not None
            and combined_components > 0
            and pd.notna(crop_sales)
            and pd.notna(animal_sales)
        ):
            pct_crops   = (crop_sales   / combined_components) * 100
            pct_animals = (animal_sales / combined_components) * 100
            add("pct_sales_crops",   pct_crops,   msg_if_none="not available")
            add("pct_sales_animals", pct_animals, msg_if_none="not available")
        else:
            msg = "not available (insufficient data to compute sales shares)"
            add("pct_sales_crops",   None, msg_if_none=msg)
            add("pct_sales_animals", None, msg_if_none=msg)


        # --- Land use derived metrics ---------------------------------------
        land_total = row.get("farm_acres_operated")

        # Always emit land_in_farms_acres
        if pd.notna(land_total):
            add("land_in_farms_acres", land_total)
        else:
            add("land_in_farms_acres", None, msg_if_none="not available (missing acres operated)")

        # Get numeric components
        land_cropland = row.get("land_cropland_acres")
        land_pasture  = row.get("land_pastureland_acres")
        land_woodland = row.get("land_woodland_acres")
        land_other    = row.get("land_other_acres")

        # If land_total is numeric, we can attempt both sanity check AND percentage calculation
        if pd.notna(land_total) and land_total > 0:

            # --- Sanity check ------------------------------------
            imported_sum = sum(
                v for v in [land_cropland, land_pasture, land_woodland, land_other]
                if pd.notna(v)
            )

            if imported_sum > 0:
                diff = abs(imported_sum - land_total)
                tolerance = land_total * 0.01

                if diff > tolerance:
                    logging.warning(
                        f"[LAND-USE SANITY CHECK] "
                        f"{key['county_name']} {key['year']}: "
                        f"AG LAND components sum to {imported_sum:,.0f} acres, "
                        f"but land in farms (acres operated) is {land_total:,.0f}. "
                        f"Difference = {diff:,.0f} acres (>1%)."
                    )

            # --- Percentages -------------------------------------
            pct_cropland = (land_cropland / land_total * 100) if pd.notna(land_cropland) else None
            pct_pasture  = (land_pasture  / land_total * 100) if pd.notna(land_pasture)  else None
            pct_woodland = (land_woodland / land_total * 100) if pd.notna(land_woodland) else None
            pct_other    = (land_other    / land_total * 100) if pd.notna(land_other)    else None

            add("pct_land_cropland",    pct_cropland, msg_if_none="not available")
            add("pct_land_pastureland", pct_pasture,  msg_if_none="not available")
            add("pct_land_woodland",    pct_woodland, msg_if_none="not available")
            add("pct_land_other",       pct_other,    msg_if_none="not available")

        else:
            # Unified fallback for all %
            msg = "not available (insufficient data to compute land shares)"
            add("pct_land_cropland",    None, msg_if_none=msg)
            add("pct_land_pastureland", None, msg_if_none=msg)
            add("pct_land_woodland",    None, msg_if_none=msg)
            add("pct_land_other",       None, msg_if_none=msg)

    return pd.DataFrame(derived_rows)

