# db.py
# DuckDB connection & helpers

import os
import logging
from typing import Optional, List

import duckdb
import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------

def get_duckdb_path() -> str:
    return os.getenv("FOODSHED_DUCKDB_PATH", "foodshed.duckdb")


def get_connection() -> duckdb.DuckDBPyConnection:
    path = get_duckdb_path()
    logger.info(f"Connecting to DuckDB at {path}")
    return duckdb.connect(path)


# ---------------------------------------------------------------------------
# Table schemas (per logical data table)
# ---------------------------------------------------------------------------

# Common columns for all long-format metric tables
COMMON_COLUMNS: List[str] = [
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
]

# Extra columns per table (if any)
EXTRA_COLUMNS_BY_TABLE = {
    # Foodshed Farm Totals by County uses only the common columns
    "foodshed_farm_totals": [],

    # Foodshed Production Profile by County adds commodity_group
    "foodshed_production_profile": ["commodity_group"],
}


def _all_columns_for_table(table_name: str) -> List[str]:
    return COMMON_COLUMNS + EXTRA_COLUMNS_BY_TABLE.get(table_name, [])


# ---------------------------------------------------------------------------
# Create tables if not exists
# ---------------------------------------------------------------------------

def ensure_table(con: duckdb.DuckDBPyConnection, table_name: str) -> None:
    """
    Ensure the DuckDB table for the given logical data table exists.
    Each table uses a fixed long-format schema.
    """
    cols = _all_columns_for_table(table_name)

    # Build column DDL
    ddl_cols = []
    for c in cols:
        if c in {"is_derived"}:
            ddl_cols.append(f"{c} BOOLEAN")
        elif c in {"year"}:
            ddl_cols.append(f"{c} INTEGER")
        elif c in {"value_numeric"}:
            ddl_cols.append(f"{c} DOUBLE")
        else:
            ddl_cols.append(f"{c} TEXT")

    ddl_cols.append("created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")

    ddl = f"""
        CREATE TABLE IF NOT EXISTS {table_name} (
            {", ".join(ddl_cols)}
        );
    """

    logger.info(f"Ensuring table exists: {table_name}")
    con.execute(ddl)


# ---------------------------------------------------------------------------
# Load & insert helpers
# ---------------------------------------------------------------------------

def load_existing_rows(
    con: duckdb.DuckDBPyConnection,
    table_name: str,
    state_name: str,
    counties: List[str],
    years: List[int],
) -> pd.DataFrame:
    """
    Load any existing rows from the table for the requested state/counties/years.
    """
    if not counties or not years:
        return pd.DataFrame()

    query = f"""
        SELECT *
        FROM {table_name}
        WHERE state_name = ?
          AND county_name IN ({", ".join(["?"] * len(counties))})
          AND year IN ({", ".join(["?"] * len(years))})
    """

    params = [state_name, *counties, *years]
    df = con.execute(query, params).fetchdf()
    logger.info(
        f"Loaded {len(df)} existing rows from {table_name} "
        f"for {state_name}, {counties}, {years}"
    )
    return df


def insert_rows(
    con: duckdb.DuckDBPyConnection,
    table_name: str,
    df: pd.DataFrame,
) -> None:
    """
    Insert new rows into the specified DuckDB table using the shared schema.
    Any missing columns are filled with NULL; extra columns are ignored.
    """
    if df.empty:
        return

    cols = _all_columns_for_table(table_name)

    # Ensure all expected columns exist in df (add missing as None)
    for c in cols:
        if c not in df.columns:
            df[c] = None

    # Restrict to the known columns only
    df_insert = df[cols].copy()

    logger.info(
        f"Inserting {len(df_insert)} rows into {table_name} "
        f"(columns: {', '.join(cols)})"
    )

    con.register("df_new", df_insert)

    col_list = ", ".join(cols)
    con.execute(
        f"""
        INSERT INTO {table_name} ({col_list})
        SELECT {col_list} FROM df_new
        """
    )

    con.unregister("df_new")
