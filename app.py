# app.py
# Streamlit UI (filters + table + CSV + summaries)
# This wires everything together for Foodshed Farm Totals by County as v1.

import logging
from typing import List, Dict, Any

import streamlit as st
import pandas as pd

from dotenv import load_dotenv
load_dotenv()

from db import (
    get_connection,
    ensure_table,
    load_existing_rows,
    insert_rows,
)
from tables import foodshed_farm_totals, foodshed_production_profile
from summaries import summarize_today_vs_national, summarize_trend_vs_itself

# --- Colored logging setup -----------------------------------------------

class ColorFormatter(logging.Formatter):
    # Basic ANSI color codes
    COLORS = {
        "DEBUG": "\033[36m",   # cyan
        "INFO": "\033[32m",    # green
        "WARNING": "\033[33m", # yellow
        "ERROR": "\033[31m",   # red
        "CRITICAL": "\033[41m" # red background
    }
    RESET = "\033[0m"

    def format(self, record):
        # Use the base format first
        msg = super().format(record)
        color = self.COLORS.get(record.levelname)
        if color:
            return f"{color}{msg}{self.RESET}"
        return msg

handler = logging.StreamHandler()
handler.setFormatter(ColorFormatter("%(levelname)s:%(name)s:%(message)s"))

root_logger = logging.getLogger()
root_logger.handlers = [handler]
root_logger.setLevel(logging.INFO)

logger = logging.getLogger(__name__)

# --- Main App -----------------------------------------------

SUPPORTED_YEARS = [1997, 2002, 2007, 2012, 2017, 2022]

def find_land_use_issues(df: pd.DataFrame, tolerance_ratio: float = 0.01) -> list[str]:
    """
    Inspect land-use metrics in df and return a list of human-readable warnings
    when cropland + pastureland + woodland + other differ from land_in_farms
    by more than the given tolerance ratio (default 1%).
    """
    issues: list[str] = []

    # Only look at land_use part
    df_land = df[df["part"] == "land_use"].copy()
    if df_land.empty:
        return issues

    # Pivot to get each metric_id into its own column
    pivot = df_land.pivot_table(
        index=["county_name", "year"],
        columns="metric_id",
        values="value_numeric",
        aggfunc="first",
    ).reset_index()

    for _, row in pivot.iterrows():
        county = row["county_name"]
        year = int(row["year"])

        land_total = row.get("land_in_farms_acres")
        if pd.isna(land_total) or land_total <= 0:
            continue

        land_cropland = row.get("land_cropland_acres")
        land_pasture = row.get("land_pastureland_acres")
        land_woodland = row.get("land_woodland_acres")
        land_other = row.get("land_other_acres")

        imported_sum = sum(
            v for v in [land_cropland, land_pasture, land_woodland, land_other]
            if pd.notna(v)
        )

        if pd.isna(imported_sum):
            continue

        diff = abs(imported_sum - land_total)
        tolerance = land_total * tolerance_ratio

        if diff > tolerance:
            issues.append(
                f"{county} {year}: AG land components sum to {imported_sum:,.0f} acres, "
                f"but land in farms (acres operated) is {land_total:,.0f} "
                f"(difference {diff:,.0f} acres, > {tolerance_ratio*100:.1f}%)."
            )

    return issues

# ---------------------------------------------------------------------------
# Table registry
# ---------------------------------------------------------------------------

TABLE_REGISTRY: Dict[str, Dict[str, Any]] = {
    foodshed_farm_totals.table_label: {
        "module": foodshed_farm_totals,
        "table_name": "foodshed_farm_totals",
        "supports_summaries": True,
    },
    foodshed_production_profile.table_label: {
        "module": foodshed_production_profile,
        "table_name": "foodshed_production_profile",
        "supports_summaries": False,  # for now
    },
}


def main():
    st.set_page_config(
        page_title="Foodshed Data App",
        layout="wide",
    )

    st.title("Foodshed Data App")

    # VERSION
    st.html("<p>Version: v0.1.0 - Baseline Foodshed Farm Totals by County</p>")

    # Sidebar: filters
    st.sidebar.header("Filters")

    state_name = st.sidebar.text_input("State", value="FLORIDA")

    counties_input = st.sidebar.text_area(
        "Counties (comma-separated)",
        value="Martin, Indian River, Okeechobee, St. Lucie",
        help="Enter county names as used by NASS (e.g., 'Martin', 'Indian River').",
    )
    counties: List[str] = [c.strip() for c in counties_input.split(",") if c.strip()]

    years = st.sidebar.multiselect(
        "Census years",
        options=SUPPORTED_YEARS,
        default=SUPPORTED_YEARS,
    )

    table_label = st.sidebar.selectbox(
        "Data table",
        options=list(TABLE_REGISTRY.keys()),
        index=0,
    )

    provider = st.sidebar.selectbox(
        "Summaries provider",
        options=["off (deterministic only)"],
        index=0,
        help="AI providers can be added later; currently deterministic summaries only.",
    )

    st.sidebar.markdown("---")
    run_button = st.sidebar.button("Load data")

    if not run_button:
        st.info("Set filters on the left and click **Load data**.")
        return

    if not counties or not years:
        st.warning("Please specify at least one county and one year.")
        return

    table_info = TABLE_REGISTRY[table_label]
    table_module = table_info["module"]
    table_name = table_info["table_name"]
    supports_summaries = table_info["supports_summaries"]

    con = get_connection()
    ensure_table(con, table_name)

    # Load any existing rows for this table/state/counties/years
    existing = load_existing_rows(con, table_name, state_name, counties, years)

    # Figure out which (county, year) combos are missing for this table
    combos_all = {(c, y) for c in counties for y in years}
    if existing.empty:
        combos_existing = set()
    else:
        combos_existing = set(
            (row["county_name"], int(row["year"]))
            for _, row in existing.iterrows()
        )

    missing_combos = combos_all - combos_existing

    if missing_combos:
        missing_counties = sorted({c for (c, _) in missing_combos})
        missing_years = sorted({y for (_, y) in missing_combos})

        st.info(
            f"Fetching data from QuickStats for table '{table_label}' "
            f"for {len(missing_counties)} county(ies), {len(missing_years)} year(s)..."
        )

        df_new = table_module.fetch_and_build(
            state_name=state_name,
            counties=missing_counties,
            years=missing_years,
        )

        if not df_new.empty:
            # We already restricted to the missing counties/years above,
            # so we can insert everything we got back.
            df_new["year"] = df_new["year"].astype(int)
            insert_rows(con, table_name, df_new)
            df_all = pd.concat([existing, df_new], ignore_index=True)
        else:
            df_all = existing
    else:
        df_all = existing


    if df_all.empty:
        st.warning("No data returned for the selected filters.")
        return

    # -----------------------------------------------------------------------
    # Quick visual grouping: filter & group by `part`
    # -----------------------------------------------------------------------

    # Find available parts for this table (e.g., farm_operations, land_use, sales_type, ag_products, commodity_group)
    available_parts = sorted({p for p in df_all["part"].dropna().unique()})

    st.sidebar.markdown("---")
    selected_parts = st.sidebar.multiselect(
        "Show sections (parts)",
        options=available_parts,
        default=available_parts,
        help="Quickly filter the table by logical section (e.g., farm operations, land use, sales).",
    )

    if selected_parts:
        df_all = df_all[df_all["part"].isin(selected_parts)].copy()
    else:
        st.warning("No sections selected; showing all parts.")
        # if user deselects all, show everything; do nothing to df_all

    # -----------------------------------------------------------------------
    # Surface land-use reconciliation issues in the UI
    # -----------------------------------------------------------------------
    land_use_issues = find_land_use_issues(df_all)

    if land_use_issues:
        # Show a concise warning with the first few issues
        st.warning(
            "Some land-use categories do not fully reconcile with total land in farms "
            "(acres operated) for the selected counties/years."
        )
        # Show up to 5 detailed lines
        for line in land_use_issues[:5]:
            st.write(f"- {line}")
        if len(land_use_issues) > 5:
            st.write(f"...and {len(land_use_issues) - 5} more.")

    # -----------------------------------------------------------------------
    # Main results table
    # -----------------------------------------------------------------------

    st.subheader(f"Results table (long format): {table_label}")

    # Base display columns
    display_cols = [
        "state_name",
        "county_name",
        "year",
        "part",
        "metric_label",
        "unit",
        "value_raw",
        "value_numeric",
        "is_derived",
        "source",
    ]

    # Add commodity_group if present for this table
    if "commodity_group" in df_all.columns:
        display_cols.insert(4, "commodity_group")  # after year

    df_display = (
        df_all[display_cols]
        .sort_values(["county_name", "year", "part", "metric_label"])
    )

    # Nice formatting for numeric values on screen (commas, no decimals)
    try:
        styled = df_display.style.format(
            subset=["value_numeric"],
            formatter="{:,.0f}".format,
        )
        st.dataframe(styled, use_container_width=True)
    except Exception:
        # Fallback in case of any weird type issues
        st.dataframe(df_display, use_container_width=True)

    # Export CSV
    csv = df_display.to_csv(index=False)
    st.download_button(
        label="Download CSV",
        data=csv,
        file_name=f"{table_name}.csv",
        mime="text/csv",
    )

    # -----------------------------------------------------------------------
    # Grouped view by part (expanders)
    # -----------------------------------------------------------------------

    st.subheader("Grouped view by section")

    for part in available_parts:
        if selected_parts and part not in selected_parts:
            continue

        df_part = df_display[df_display["part"] == part]
        if df_part.empty:
            continue

        pretty_part = part.replace("_", " ").title()

        with st.expander(pretty_part, expanded=False):
            st.dataframe(df_part, use_container_width=True)

    # -----------------------------------------------------------------------
    # Summaries (currently only for Foodshed Farm Totals)
    # -----------------------------------------------------------------------

    st.subheader("Summaries")

    if not supports_summaries:
        st.info(
            "Summaries are not yet implemented for this data table. "
            "They are currently available only for 'Foodshed Farm Totals by County'."
        )
        return

    min_year = int(df_all["year"].min())
    max_year = int(df_all["year"].max())

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Today vs National (deterministic)**")
        summary_today = summarize_today_vs_national(df_all, latest_year=max_year)
        st.write(summary_today)

    with col2:
        st.markdown("**Trend vs Itself (deterministic)**")
        summary_trend = summarize_trend_vs_itself(
            df_all, earliest_year=min_year, latest_year=max_year
        )
        st.write(summary_trend)


if __name__ == "__main__":
    main()