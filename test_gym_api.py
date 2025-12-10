"""
test_gym_api.py

A script that gives visualizations of the gym data.
"""

from __future__ import annotations

import os
import json
from typing import Any, Dict, List, Optional

import requests
from requests import Session
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter


# ---------- Configuration ----------

UPLIFT_URL = os.environ.get(
    "UPLIFT_GRAPHQL_URL",
    "https://uplift-backend.cornellappdev.com/graphql",
)

DEFAULT_TIMEOUT = float(os.environ.get("UPLIFT_TIMEOUT_SECONDS", "20"))

# Respect optional global token if present
ENV_TOKEN = os.environ.get("UPLIFT_TOKEN")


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
        # Return a useful error
        raise RuntimeError(f"Non-JSON response from GraphQL endpoint: {e}\nBody: {resp.text[:500]}")

    # GraphQL-level errors
    if "errors" in data and data["errors"]:
        # Collect messages for clarity
        messages = "; ".join(err.get("message", "Unknown GraphQL error") for err in data["errors"])
        # Include the path of the first error if present
        path = data["errors"][0].get("path")
        if path:
            messages += f" [path={path}]"
        raise RuntimeError(f"GraphQL error(s): {messages}")

    return data.get("data", {})


# ---------- Functions (same as MCP tools) ----------

def get_all_gyms(token: Optional[str] = None) -> List[Dict[str, Any]]:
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
    return gyms


def get_hourly_average_capacity(
    facility_id: int,
    token: Optional[str] = None
) -> List[Dict[str, Any]]:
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
    return items


def get_user_by_netid(
    netid: str,
    token: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Look up users by netId. Many deployments require auth for this.

    Args:
      netid: e.g. "dj294"
      token: Optional Bearer token.

    Returns:
      List[User] (id, netId, name) if available.
    """
    query = """
    query GetUserByNetId($netId: String!) {
      getUserByNetId(netId: $netId) {
        id
        netId
        name
      }
    }
    """
    data = _run_graphql(query, {"netId": netid}, token=token)
    users = data.get("getUserByNetId", []) or []
    return users


def list_facilities(token: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Convenience function: flatten all facilities with their IDs and gym context.
    Helpful to discover valid facility IDs for capacity queries.
    """
    gyms = get_all_gyms(token=token)
    rows: List[Dict[str, Any]] = []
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


# ---------- Pretty printing functions ----------

def print_gyms(gyms: List[Dict[str, Any]]) -> None:
    """Pretty print gym data."""
    print("\n" + "=" * 80)
    print(f"ALL GYMS ({len(gyms)} total)")
    print("=" * 80)
    
    for gym in gyms:
        print(f"\n🏋️  Gym ID: {gym.get('id')}")
        print(f"   Name: {gym.get('name')}")
        
        amenities = gym.get("amenities", [])
        if amenities:
            amenity_types = [a.get("type") for a in amenities if a.get("type")]
            if amenity_types:
                print(f"   Amenities: {', '.join(amenity_types)}")
        
        facilities = gym.get("facilities", [])
        if facilities:
            print(f"   Facilities ({len(facilities)}):")
            for fac in facilities:
                print(f"      - ID: {fac.get('id')}, Name: {fac.get('name')}")
                activities = fac.get("activities", [])
                if activities:
                    needs_reserve = [a.get("needsReserve") for a in activities]
                    print(f"        Activities (needsReserve): {needs_reserve}")
                hours = fac.get("hours", [])
                if hours:
                    print(f"        Hours:")
                    for h in hours:
                        print(f"          {h.get('startTime')} - {h.get('endTime')}")
        
        classes = gym.get("classes", [])
        if classes:
            print(f"   Classes ({len(classes)}):")
            for cls in classes[:5]:  # Show first 5
                class_name = cls.get("class_", {}).get("name", "Unknown")
                print(f"      - {class_name}: {cls.get('startTime')} - {cls.get('endTime')}")
            if len(classes) > 5:
                print(f"      ... and {len(classes) - 5} more")
    
    print("\n" + "=" * 80 + "\n")


def print_capacity_data(capacity_data: List[Dict[str, Any]], facility_id: int) -> None:
    """Pretty print capacity data."""
    print("\n" + "=" * 80)
    print(f"HOURLY AVERAGE CAPACITY - Facility ID: {facility_id}")
    print(f"({len(capacity_data)} data points)")
    print("=" * 80)
    
    if not capacity_data:
        print("No capacity data available.")
        print("=" * 80 + "\n")
        return
    
    # Group by day of week for better readability
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    
    for day_idx in range(7):
        day_data = [d for d in capacity_data if d.get("dayOfWeek") == day_idx]
        if day_data:
            print(f"\n{days[day_idx]}:")
            # Sort by hour
            day_data.sort(key=lambda x: x.get("hourOfDay", 0))
            for point in day_data:
                hour = point.get("hourOfDay", 0)
                percent = point.get("averagePercent", 0.0)
                bar_length = int(percent / 2)  # Scale to 50 chars max
                bar = "█" * bar_length
                print(f"  {hour:02d}:00 - {percent:5.1f}% [{bar}]")
    
    print("\n" + "=" * 80 + "\n")


def print_users(users: List[Dict[str, Any]], netid: str) -> None:
    """Pretty print user data."""
    print("\n" + "=" * 80)
    print(f"USER LOOKUP - NetID: {netid}")
    print(f"({len(users)} result(s))")
    print("=" * 80)
    
    if not users:
        print("No users found.")
    else:
        for user in users:
            print(f"\n👤 User ID: {user.get('id')}")
            print(f"   NetID: {user.get('netId')}")
            print(f"   Name: {user.get('name')}")
    
    print("\n" + "=" * 80 + "\n")


def print_facilities(facilities: List[Dict[str, Any]]) -> None:
    """Pretty print facilities list."""
    print("\n" + "=" * 80)
    print(f"ALL FACILITIES ({len(facilities)} total)")
    print("=" * 80)
    
    for fac in facilities:
        print(f"  Facility ID: {fac.get('facilityId')}")
        print(f"    Name: {fac.get('facilityName')}")
        print(f"    Gym ID: {fac.get('gymId')}")
        print(f"    Gym Name: {fac.get('gymName')}")
        print()
    
    print("=" * 80 + "\n")


# ---------- Main test function ----------

def main():
    """Run all API tests and print results."""
    print("\n" + " CORNELL GYM API TEST SCRIPT" + "\n")
    print(f"API URL: {UPLIFT_URL}")
    if ENV_TOKEN:
        print(" Token found in environment variable")
    else:
        print(" No token in environment (some endpoints may require auth)")
    print()
    
    token = ENV_TOKEN
    
    try:
        # Test 1: Get all gyms
        print(" Testing: get_all_gyms()")
        gyms = get_all_gyms(token=token)
        print_gyms(gyms)
        
        # Test 2: List facilities (to get facility IDs)
        print(" Testing: list_facilities()")
        facilities = list_facilities(token=token)
        print_facilities(facilities)
        
        # Test 3: Get capacity for first facility (if available)
        if facilities and facilities[0].get("facilityId"):
            facility_id = facilities[0].get("facilityId")
            print(f" Testing: get_hourly_average_capacity(facility_id={facility_id})")
            capacity_data = get_hourly_average_capacity(facility_id, token=token)
            print_capacity_data(capacity_data, facility_id)
        
        # Test 4: Get user by netid (example - you can change this)
        test_netid = "dj294"  # Change this to test with a real netid
        print(f" Testing: get_user_by_netid(netid='{test_netid}')")
        try:
            users = get_user_by_netid(test_netid, token=token)
            print_users(users, test_netid)
        except Exception as e:
            print(f" Error: {e}")
            print("(This is expected if the netid doesn't exist or auth is required)\n")
        
        print(" All tests completed!")
        
    except Exception as e:
        print(f"\n Error during testing: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
