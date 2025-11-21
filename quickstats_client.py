# quickstats_client.py
# Reusable NASS QuickStats client with retries + logging.

import os
import logging
from typing import Dict, Any, List, Optional

import requests
from tenacity import retry, wait_exponential, stop_after_attempt

logger = logging.getLogger(__name__)


class QuickStatsError(Exception):
    pass


QS_BASE_URL = "https://quickstats.nass.usda.gov/api/api_GET/"


def get_api_key(explicit_key: Optional[str] = None) -> str:
    key = explicit_key or os.getenv("NASS_API_KEY")
    if not key:
        raise QuickStatsError(
            "No NASS_API_KEY set in environment and no explicit key provided."
        )
    return key


@retry(wait=wait_exponential(multiplier=1, min=1, max=10),
       stop=stop_after_attempt(5))
def _qs_get(params: Dict[str, Any]) -> Dict[str, Any]:
    resp = requests.get(QS_BASE_URL, params=params, timeout=60)
    if resp.status_code != 200:
        raise QuickStatsError(
            f"QuickStats HTTP {resp.status_code}: {resp.text[:500]}"
        )
    return resp.json()


def quickstats_get_rows(
    base_params: Dict[str, Any],
    api_key: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Convenience wrapper that:
      - injects API key
      - calls QuickStats with retries
      - returns 'data' list, or [] if none
    """
    key = get_api_key(api_key)
    params = {"key": key, **base_params}

    logger.info(f"QuickStats request: {params}")
    data = _qs_get(params)

    if "error" in data:
        raise QuickStatsError(str(data["error"]))

    rows = data.get("data", [])
    logger.info(f"QuickStats returned {len(rows)} rows")
    return rows
