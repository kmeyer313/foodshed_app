# tables/foodshed_production_profile.py

# Foodshed Production Profile by Commodity Group

from __future__ import annotations
import logging
from typing import List

import pandas as pd

from quickstats_client import quickstats_get_rows
from .base_table import MetricDefinition

logger = logging.getLogger(__name__)

table_id = "foodshed_production_profile"
table_label = "Foodshed Production Profile by County"

# For now, a single generic metric definition:
metrics = {
    "sales_by_group": MetricDefinition(
        metric_id="sales_by_group",
        label="Value of sales by commodity group",
        unit="$",
        part="commodity_group",
        is_derived=False,
        base_params=None,  # dynamic; params constructed in code
    )
}


def _clean_value(raw: str) -> float | None:
    if raw is None:
        return None
    s = str(raw).strip().upper()
    if s in {"(D)", "(Z)", "(NA)", "", "NONE"}:
        return None
    return float(s.replace(",", ""))


def fetch_and_build(
    state_name: str,
    counties: List[str],
    years: List[int],
) -> pd.DataFrame:
    """
    Foodshed Production Profile by County

    For each state, county, year:
      - Pull all CENSUS SALES ($) rows for CROPS and ANIMALS & PRODUCTS
        at COUNTY level, domain TOTAL.
      - Aggregate by group_desc (NASS commodity group).
      - Return long-format rows:
          state_name, state_alpha, county_name, county_ansi, year,
          metric_id="sales_by_group",
          metric_label="Value of sales by commodity group",
          part="commodity_group",
          is_derived=False,
          unit="$",
          plus a commodity_group / group_desc column in value_raw / value_numeric
          (see below).
    """
    sectors = ["CROPS", "ANIMALS & PRODUCTS"]
    all_raw_rows: list[dict] = []

    for county in counties:
        for year in years:
            for sector in sectors:
                params = {
                    "source_desc": "CENSUS",
                    "sector_desc": sector,
                    "statisticcat_desc": "SALES",
                    "unit_desc": "$",
                    "domain_desc": "TOTAL",
                    "agg_level_desc": "COUNTY",
                    "state_name": state_name,
                    "county_name": county,
                    "year": str(year),
                }

                try:
                    rows = quickstats_get_rows(params)
                except Exception as e:
                    logger.error(
                        f"QuickStats error in production profile "
                        f"for {sector}, {county}, {year}: {e}"
                    )
                    continue

                all_raw_rows.extend(rows)

    if not all_raw_rows:
        return pd.DataFrame(
            columns=[
                "state_name",
                "state_alpha",
                "county_name",
                "county_ansi",
                "year",
                "metric_id",
                "metric_label",
                "part",
                "is_derived",
                "unit",
                "value_raw",
                "value_numeric",
                "source",
                "commodity_group",
            ]
        )

    df_raw = pd.DataFrame(all_raw_rows)

    # Clean numeric values
    df_raw["value_numeric"] = df_raw["Value"].apply(_clean_value)

    # Aggregate by NASS commodity group_desc
    grouped = (
        df_raw.groupby(
            [
                "state_name",
                "state_alpha",
                "county_name",
                "county_ansi",
                "year",
                "group_desc",
            ],
            as_index=False,
        )["value_numeric"]
        .sum()
    )

    # Build long-format table rows using our generic metric definition
    metric = metrics["sales_by_group"]
    records: list[dict] = []

    for _, row in grouped.iterrows():
        records.append(
            {
                "state_name": row["state_name"],
                "state_alpha": row["state_alpha"],
                "county_name": row["county_name"],
                "county_ansi": row["county_ansi"],
                "year": int(row["year"]),
                "metric_id": metric.metric_id,
                "metric_label": metric.label,
                "part": metric.part,  # "commodity_group"
                "is_derived": metric.is_derived,
                "unit": metric.unit,
                "value_raw": str(row["value_numeric"]) if pd.notna(row["value_numeric"]) else None,
                "value_numeric": row["value_numeric"],
                "source": "quickstats",
                "commodity_group": row["group_desc"],  # NASS group name, e.g. "FIELD CROPS"
            }
        )

    df_out = pd.DataFrame(records)

    return df_out
