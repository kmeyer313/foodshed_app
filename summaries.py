# summaries.py
# Deterministic stub (Epic 2 hook)
# For now, just deterministic summaries based on this one table; AI providers can be wired in later.

from __future__ import annotations
from typing import Literal

import pandas as pd

Provider = Literal["off", "openai", "anthropic"]


def summarize_today_vs_national(
    df: pd.DataFrame,
    latest_year: int,
) -> str:
    """
    Very simple deterministic summary across selected counties
    for the latest year. Can be replaced/augmented by AI later.
    Expects Foodshed Farm Totals long-format df.
    """
    if df.empty:
        return f"No data available for {latest_year}."

    df_year = df[df["year"] == latest_year]

    # Example: sum number of farms and total sales
    farms = (
        df_year[df_year["metric_id"] == "farm_num_operations"]["value_numeric"]
        .sum(min_count=1)
    )
    sales = (
        df_year[df_year["metric_id"] == "sales_ag_products_total"]["value_numeric"]
        .sum(min_count=1)
    )

    parts = [f"For {latest_year},"]
    if pd.notna(farms):
        parts.append(f"the selected counties have a total of {int(farms):,} farms")
    if pd.notna(sales):
        parts.append(
            f"and an aggregate market value of agricultural products sold of "
            f"USD {sales:,.0f}."
        )
    return " ".join(parts)


def summarize_trend_vs_itself(
    df: pd.DataFrame,
    earliest_year: int,
    latest_year: int,
) -> str:
    if df.empty:
        return f"No data available between {earliest_year} and {latest_year}."

    subset = df[
        df["metric_id"] == "sales_ag_products_total"
    ]

    early = subset[subset["year"] == earliest_year]["value_numeric"].sum(min_count=1)
    late = subset[subset["year"] == latest_year]["value_numeric"].sum(min_count=1)

    if pd.isna(early) or pd.isna(late) or early <= 0:
        return (
            f"Market value trends between {earliest_year} and {latest_year} "
            f"cannot be computed due to missing or zero baseline data."
        )

    change = late - early
    pct_change = (change / early) * 100

    direction = "increased" if change > 0 else "decreased"
    return (
        f"Between {earliest_year} and {latest_year}, the aggregate market value of "
        f"agricultural products sold in the selected counties {direction} "
        f"from USD {early:,.0f} to USD {late:,.0f}, "
        f"a change of {pct_change:+.1f}%."
    )
