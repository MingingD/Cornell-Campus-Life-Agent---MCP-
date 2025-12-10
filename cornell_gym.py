"""

An MCP stdio server for the Cornell AppDev Uplift GraphQL API.

Tools
-----
- get_all_gyms() -> List[Gym]
- get_hourly_average_capacity(facility_id: int, token?: str) -> List[CapacityPoint]
- get_user_by_netid(netid: str, token?: str) -> List[User]
- list_facilities(token?: str) -> List[FacilityFlat]

Run
---
1) pip install "mcp[cli]" requests urllib3
2) python cornell_gym.py  (or use `mcp dev cornell_gym.py`)

MCP Host
--------
Configure MCP host i.e., Claude Desktop to launch this script as an stdio server.
"""

from __future__ import annotations

import os
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TypedDict

import requests
from requests import Session
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter

from mcp.server.fastmcp import FastMCP


# ---------- Configuration ----------

UPLIFT_URL = os.environ.get(
    "UPLIFT_GRAPHQL_URL",
    "https://uplift-backend.cornellappdev.com/graphql",
)

DEFAULT_TIMEOUT = float(os.environ.get("UPLIFT_TIMEOUT_SECONDS", "20"))

ENV_TOKEN = os.environ.get("UPLIFT_TOKEN")


# ---------- Types (for convience) ----------

class Amenity(TypedDict, total=False):
    type: Optional[str]


class Activity(TypedDict, total=False):
    needsReserve: Optional[bool]


class Hours(TypedDict, total=False):
    startTime: Optional[str]
    endTime: Optional[str]


class Facility(TypedDict, total=False):
    id: Optional[int]
    name: Optional[str]
    activities: List[Activity]
    hours: List[Hours]


class ClassInfo(TypedDict, total=False):
    name: Optional[str]


class ClassEntry(TypedDict, total=False):
    class_: ClassInfo
    startTime: Optional[str]
    endTime: Optional[str]


class Gym(TypedDict, total=False):
    id: Optional[int]
    name: Optional[str]
    amenities: List[Amenity]
    facilities: List[Facility]
    classes: List[ClassEntry]


class CapacityPoint(TypedDict, total=False):
    averagePercent: Optional[float]
    hourOfDay: Optional[int]
    dayOfWeek: Optional[int]


class User(TypedDict, total=False):
    id: Optional[int]
    netId: Optional[str]
    name: Optional[str]


class FacilityFlat(TypedDict, total=False):
    facilityId: Optional[int]
    facilityName: Optional[str]
    gymId: Optional[int]
    gymName: Optional[str]


# ---------- MCP Server ----------

mcp = FastMCP("Uplift GraphQL MCP")


# ---------- HTTP / GraphQL helpers ----------

def _build_session() -> Session:
    session = requests.Session()
    # Retry on transient errors
    retry = Retry(
        total=3,
        backoff_factor=0.3,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["POST"]),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


SESSION = _build_session()


def _headers(token: Optional[str]) -> Dict[str, str]:
    hdrs = {"Content-Type": "application/json"}
    tok = token or ENV_TOKEN
    if tok:
        hdrs["Authorization"] = f"Bearer {tok}"
    return hdrs


def _run_graphql(
    query: str,
    variables: Optional[Dict[str, Any]] = None,
    *,
    token: Optional[str] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"query": query}
    if variables:
        payload["variables"] = variables

    resp = SESSION.post(
        UPLIFT_URL,
        headers=_headers(token),
        json=payload,
        timeout=DEFAULT_TIMEOUT,
    )

    # network-level errors
    resp.raise_for_status()

    try:
        data = resp.json()
    except Exception as e:
        # Return a useful error MCP can surface
        raise RuntimeError(f"Non-JSON response from GraphQL endpoint: {e}\nBody: {resp.text[:500]}")

    # GraphQL-level errors
    if "errors" in data and data["errors"]:
        # Collect messages for clarity
        messages = "; ".join(err.get("message", "Unknown GraphQL error") for err in data["errors"])
        path = data["errors"][0].get("path")
        if path:
            messages += f" [path={path}]"
        raise RuntimeError(f"GraphQL error(s): {messages}")

    return data.get("data", {})


# ---------- helpers ----------

def _convert_timestamp_to_string(value: Any) -> Optional[str]:
    """
    Convert Unix timestamp (int) to ISO 8601 string format.
    If already a string, return as-is. If None, return None.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        try:
            dt = datetime.fromtimestamp(value, tz=timezone.utc)
            return dt.isoformat()
        except (ValueError, OSError):
            return str(value)
    return str(value)


def _convert_day_of_week_to_int(value: Any) -> Optional[int]:
    """
    Convert day-of-week string ("MONDAY", "TUESDAY", etc.) to integer (0-6).
    If already an int, return as-is. If None, return None.
    """
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        day_map = {
            "MONDAY": 0,
            "TUESDAY": 1,
            "WEDNESDAY": 2,
            "THURSDAY": 3,
            "FRIDAY": 4,
            "SATURDAY": 5,
            "SUNDAY": 6,
        }
        upper = value.upper()
        if upper in day_map:
            return day_map[upper]
        try:
            return int(value)
        except ValueError:
            pass
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def _normalize_gym_data(gym: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize gym data: convert timestamps to strings."""
    normalized = gym.copy()
    
    # Normalize facility hours
    if "facilities" in normalized and isinstance(normalized["facilities"], list):
        normalized["facilities"] = [
            {
                **fac,
                "hours": [
                    {
                        "startTime": _convert_timestamp_to_string(h.get("startTime")),
                        "endTime": _convert_timestamp_to_string(h.get("endTime")),
                    }
                    for h in (fac.get("hours") or [])
                ]
            }
            for fac in normalized["facilities"]
        ]
    
    # Normalize class times
    if "classes" in normalized and isinstance(normalized["classes"], list):
        normalized["classes"] = [
            {
                **cls,
                "startTime": _convert_timestamp_to_string(cls.get("startTime")),
                "endTime": _convert_timestamp_to_string(cls.get("endTime")),
            }
            for cls in normalized["classes"]
        ]
    
    return normalized


def _normalize_capacity_data(capacity: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize capacity data: convert dayOfWeek string to int."""
    normalized = capacity.copy()
    if "dayOfWeek" in normalized:
        normalized["dayOfWeek"] = _convert_day_of_week_to_int(normalized["dayOfWeek"])
    return normalized


# ---------- Tools ----------

@mcp.tool()
def get_all_gyms(token: Optional[str] = None) -> List[Gym]:
    """
    Fetch all gyms with amenities, facilities (activities & hours), and classes.
    Some backends expose this publicly; `token` is accepted in case auth is required.
    """
    query = """
    query GetAllGyms {
      getAllGyms {
        id
        name
        amenities { type }
        facilities {
          id
          name
          activities { needsReserve }
          hours { startTime endTime }
        }
        classes {
          class_ { name }
          startTime
          endTime
        }
      }
    }
    """
    data = _run_graphql(query, token=token)
    gyms = data.get("getAllGyms", []) or []
    # Normalize timestamps to strings
    normalized_gyms = [_normalize_gym_data(gym) for gym in gyms]
    return normalized_gyms


@mcp.tool()
def get_hourly_average_capacity(
    facility_id: int,
    token: Optional[str] = None
) -> List[CapacityPoint]:
    """
    Get hourly average capacity for a specific facility.

    Args:
      facility_id: Facility ID (int).
      token: Optional Bearer token. If omitted, uses UPLIFT_TOKEN env var if set.

    Returns:
      List of { averagePercent, hourOfDay, dayOfWeek }.
    """
    query = """
    query HourlyCapacity($facilityId: Int!) {
      getHourlyAverageCapacitiesByFacilityId(facilityId: $facilityId) {
        averagePercent
        hourOfDay
        dayOfWeek
      }
    }
    """
    data = _run_graphql(query, {"facilityId": facility_id}, token=token)
    items = data.get("getHourlyAverageCapacitiesByFacilityId", []) or []
    # Normalize dayOfWeek strings to integers
    normalized_items = [_normalize_capacity_data(item) for item in items]
    return normalized_items  # type: ignore[return-value]


# @mcp.tool()
# def get_user_by_netid(
#     netid: str,
#     token: Optional[str] = None
# ) -> List[User]:
#     """
#     Look up users by netId. Many deployments require auth for this.

#     Args:
#       netid: e.g. "dj294"
#       token: Optional Bearer token.

#     Returns:
#       List[User] (id, netId, name) if available.
#     """
#     query = """
#     query GetUserByNetId($netId: String!) {
#       getUserByNetId(netId: $netId) {
#         id
#         netId
#         name
#       }
#     }
#     """
#     data = _run_graphql(query, {"netId": netid}, token=token)
#     users = data.get("getUserByNetId", []) or []
#     return users  # type: ignore[return-value]


@mcp.tool()
def list_facilities(token: Optional[str] = None) -> List[FacilityFlat]:
    """
    Convenience tool: flatten all facilities with their IDs and gym context.
    Helpful to discover valid facility IDs for capacity queries.
    """
    gyms = get_all_gyms(token=token)
    rows: List[FacilityFlat] = []
    for g in gyms:
        gym_id = g.get("id")
        gym_name = g.get("name")
        for f in (g.get("facilities") or []):
            rows.append(
                {
                    "facilityId": f.get("id"),
                    "facilityName": f.get("name"),
                    "gymId": gym_id,
                    "gymName": gym_name,
                }
            )
    return rows


# ---------- Entrypoint ----------

def main() -> None:
    # Start stdio MCP server
    mcp.run()


if __name__ == "__main__":
    main()
