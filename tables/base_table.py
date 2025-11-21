# tables/base_table.py
# Generic table abstraction
# This lets you plug in more tables later.

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any, List, Protocol

import pandas as pd


@dataclass
class MetricDefinition:
    metric_id: str
    label: str
    unit: str
    part: str
    is_derived: bool
    base_params: Dict[str, Any] | None = None  # QuickStats params if base metric


class TableDefinition(Protocol):
    """
    A protocol that each data-table module (e.g., Foodshed Farm Totals)
    will implement.
    """

    table_id: str
    table_label: str
    metrics: Dict[str, MetricDefinition]

    def fetch_and_build(
        self,
        state_name: str,
        counties: List[str],
        years: List[int],
    ) -> pd.DataFrame:
        """
        Returns long-format df with schema matching foodshed_farm_totals:
        state_name, state_alpha, county_name, county_ansi, year,
        metric_id, metric_label, part, is_derived, unit,
        value_raw, value_numeric, source.
        """
        ...
