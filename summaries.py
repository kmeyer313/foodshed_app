# summaries.py
# Deterministic summaries (Epic 2 hook)
# For now, just deterministic summaries based on Foodshed Farm Totals.
# AI providers (OpenAI, Anthropic) can be wired in later.

from __future__ import annotations
from typing import Literal

import pandas as pd

Provider = Literal["off", "openai", "anthropic"]


def _sum_metric(df: pd.DataFrame, metric_id: str, year: int | None = None) -> float | pd.NA:
    """
    Helper to sum value_numeric for a given metric_id (and optional year)
    across all selected counties. Returns NaN if no numeric values are present.
    """
    sub = df[df["metric_id"] == metric_id]
    if year is not None:
        sub = sub[sub["year"] == year]
    if sub.empty:
        return pd.NA
    return sub["value_numeric"].sum(min_count=1)


def summarize_today_vs_national(
    df: pd.DataFrame,
    latest_year: int,
) -> str:
    """
    Deterministic summary across selected counties for the latest year.
    Expects the Foodshed Farm Totals long-format df.

    Uses:
    - farm_num_operations
    - sales_ag_products_total  (COMMODITY TOTALS - SALES, MEASURED IN $)
    - operations_with_sales    (COMMODITY TOTALS - OPERATIONS WITH SALES), if present
    - land_in_farms_acres
    - land_cropland_acres, land_pastureland_acres, land_woodland_acres, land_other_acres
    """
    if df.empty:
        return f"No data available for {latest_year}."

    df_year = df[df["year"] == latest_year]

    # Farms (all operations)
    farms = _sum_metric(df_year, "farm_num_operations")

    # Market value of ag products sold (COMMODITY TOTALS)
    market_value = _sum_metric(df_year, "sales_ag_products_total")

    # Operations with sales (if that metric exists)
    if "operations_with_sales" in df_year["metric_id"].unique():
        ops_sales = _sum_metric(df_year, "operations_with_sales")
    else:
        ops_sales = pd.NA

    # Aggregate "average per farm" using totals (not by summing per-county averages)
    avg_per_farm_agg = pd.NA
    if pd.notna(market_value) and pd.notna(ops_sales) and ops_sales > 0:
        avg_per_farm_agg = market_value / ops_sales

    # Land use: aggregate acres and shares
    land_total = _sum_metric(df_year, "land_in_farms_acres")
    land_crop = _sum_metric(df_year, "land_cropland_acres")
    land_past = _sum_metric(df_year, "land_pastureland_acres")
    land_wood = _sum_metric(df_year, "land_woodland_acres")
    land_other = _sum_metric(df_year, "land_other_acres")

    parts: list[str] = [f"For {latest_year},"]

    # Farms + sales
    if pd.notna(farms):
        parts.append(f"the selected counties have a total of {int(farms):,} farms")

    if pd.notna(market_value):
        if len(parts) > 1:
            parts.append("and")
        parts.append(
            f"an aggregate market value of agricultural products sold of "
            f"USD {market_value:,.0f}"
        )
        if pd.notna(avg_per_farm_agg):
            parts.append(
                f"(averaging USD {avg_per_farm_agg:,.0f} per farm with sales)"
            )
        parts.append(".")
    else:
        # If we have farms but no market value, still say something useful
        if pd.notna(farms):
            parts.append(
                "but sales totals are not available through QuickStats for this year."
            )
        else:
            parts.append(
                "sales and farm counts are not available through QuickStats for this year."
            )

    # Operations with sales, if present
    if pd.notna(ops_sales):
        parts.append(
            f"{int(ops_sales):,} farm operations in the selected counties reported sales."
        )

    # Land use
    if pd.notna(land_total) and land_total > 0:
        crop_share = (land_crop / land_total * 100) if pd.notna(land_crop) else pd.NA
        past_share = (land_past / land_total * 100) if pd.notna(land_past) else pd.NA
        wood_share = (land_wood / land_total * 100) if pd.notna(land_wood) else pd.NA
        other_share = (land_other / land_total * 100) if pd.notna(land_other) else pd.NA

        land_sentence = (
            f"Together, farms in the selected counties operated {land_total:,.0f} acres "
            f"in {latest_year}"
        )
        shares_bits: list[str] = []
        if pd.notna(crop_share):
            shares_bits.append(f"{crop_share:.1f}% cropland")
        if pd.notna(past_share):
            shares_bits.append(f"{past_share:.1f}% pastureland")
        if pd.notna(wood_share):
            shares_bits.append(f"{wood_share:.1f}% woodland")
        if pd.notna(other_share):
            shares_bits.append(f"{other_share:.1f}% other agricultural land")

        if shares_bits:
            land_sentence += ", with " + ", ".join(shares_bits) + "."
        else:
            land_sentence += "."

        parts.append(land_sentence)

    return " ".join(parts)


def summarize_trend_vs_itself(
    df: pd.DataFrame,
    earliest_year: int,
    latest_year: int,
) -> str:
    """
    Deterministic trend summary between earliest and latest years.

    Currently focuses on:
    - Market value of ag products sold (COMMODITY TOTALS)
    - Cropland share of land in farms (aggregated across selected counties)
    """
    if df.empty:
        return f"No data available between {earliest_year} and {latest_year}."

    # --- Sales trend (COMMODITY TOTALS - SALES, MEASURED IN $) --------------
    early_mv = _sum_metric(df, "sales_ag_products_total", year=earliest_year)
    late_mv = _sum_metric(df, "sales_ag_products_total", year=latest_year)

    parts: list[str] = []

    if pd.notna(early_mv) and pd.notna(late_mv) and early_mv > 0:
        change = late_mv - early_mv
        pct_change = (change / early_mv) * 100
        direction = "increased" if change > 0 else "decreased"

        parts.append(
            f"Between {earliest_year} and {latest_year}, the aggregate market value of "
            f"agricultural products sold in the selected counties {direction} "
            f"from USD {early_mv:,.0f} to USD {late_mv:,.0f}, "
            f"a change of {pct_change:+.1f}%."
        )
    else:
        parts.append(
            f"Market value trends between {earliest_year} and {latest_year} "
            f"cannot be computed due to suppressed or missing baseline data."
        )

    # --- Land-use trend: cropland share -------------------------------------
    early_land_total = _sum_metric(df, "land_in_farms_acres", year=earliest_year)
    late_land_total = _sum_metric(df, "land_in_farms_acres", year=latest_year)

    early_land_crop = _sum_metric(df, "land_cropland_acres", year=earliest_year)
    late_land_crop = _sum_metric(df, "land_cropland_acres", year=latest_year)

    if (
        pd.notna(early_land_total)
        and early_land_total > 0
        and pd.notna(late_land_total)
        and late_land_total > 0
        and pd.notna(early_land_crop)
        and pd.notna(late_land_crop)
    ):
        early_share = (early_land_crop / early_land_total) * 100
        late_share = (late_land_crop / late_land_total) * 100
        share_change = late_share - early_share
        direction = "increased" if share_change > 0 else "decreased"

        parts.append(
            f"Over the same period, the share of cropland in total farmed acres "
            f"{direction} from {early_share:.1f}% to {late_share:.1f}%, "
            f"a change of {share_change:+.1f} percentage points."
        )
    else:
        # Only add this note if we didn't already mention land limits elsewhere
        parts.append(
            "Land-use trends (such as changes in cropland share) cannot be fully "
            "computed due to missing or suppressed acreage data in one or both years."
        )

    return " ".join(parts)
