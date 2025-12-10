"""
test_eateries_api.py

A script that gives visualizations of the eateries data.

"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import json
import difflib

import httpx

# what I can find
EATERIES_URL = "https://now.dining.cornell.edu/api/1.0/dining/eateries.json"


# ---------- HTTP + parsing helpers ----------

def fetch_eateries_data() -> Any:
    """
    Fetch the raw JSON from Cornell Dining's 'now.dining' API.
    Raises on HTTP errors, returns parsed JSON otherwise.
    """
    with httpx.Client() as client:
        resp = client.get(EATERIES_URL, timeout=15.0)
        resp.raise_for_status()
        return resp.json()


def extract_eateries_list(data: Any) -> Optional[List[Dict[str, Any]]]:
    """
    Try to find the list of eateries in the JSON.

    Common patterns:
      - Top-level 'eateries'
      - 'data' -> 'eateries'
      - Or the JSON itself is already a list
    """
    if isinstance(data, list):
        return data

    if not isinstance(data, dict):
        return None

    if "eateries" in data and isinstance(data["eateries"], list):
        return data["eateries"]

    if (
        "data" in data
        and isinstance(data["data"], dict)
        and "eateries" in data["data"]
        and isinstance(data["data"]["eateries"], list)
    ):
        return data["data"]["eateries"]

    return None


def _eatery_display_name(e: Dict[str, Any]) -> str:
    """
    Best-effort way to get a human-readable name for an eatery.
    """
    return (
        e.get("name")
        or e.get("displayName")
        or e.get("friendlyName")
        or "Unknown name"
    )


def find_eatery_exact_or_partial(
    eateries: List[Dict[str, Any]],
    name: str,
) -> Optional[Dict[str, Any]]:
    """
    First-pass matching: exact (case-insensitive) or partial substring match.
    """
    target = name.strip().lower()

    exact = None
    partial = None

    for e in eateries:
        e_name = _eatery_display_name(e).strip()
        lower = e_name.lower()

        if lower == target:
            exact = e
            break
        if target in lower and partial is None:
            partial = e

    return exact or partial


def fuzzy_best_eatery(
    eateries: List[Dict[str, Any]],
    name: str,
) -> tuple[Optional[Dict[str, Any]], float]:
    """
    Use fuzzy matching (difflib) to find the closest eatery name.

    Returns (best_eatery, similarity_score) where similarity_score is in [0, 1].
    If there are no named eateries, returns (None, 0.0).
    """
    target = name.strip().lower()
    if not target:
        return None, 0.0

    best_eatery: Optional[Dict[str, Any]] = None
    best_score: float = 0.0

    for e in eateries:
        e_name = _eatery_display_name(e).strip()
        if not e_name:
            continue
        lower = e_name.lower()

        score = difflib.SequenceMatcher(None, target, lower).ratio()
        if score > best_score:
            best_score = score
            best_eatery = e

    return best_eatery, best_score


def fuzzy_suggestions(
    eateries: List[Dict[str, Any]],
    name: str,
    max_suggestions: int = 5,
) -> List[str]:
    """
    Return up to `max_suggestions` eatery names that are close to the given name.

    This is useful for "Did you mean: Okenshields, North Star Dining Room, ...".
    """
    target = name.strip().lower()
    all_names: List[str] = []

    for e in eateries:
        e_name = _eatery_display_name(e).strip()
        if e_name:
            all_names.append(e_name)

    # difflib expects a list of strings and returns best matches
    matches = difflib.get_close_matches(
        target,
        [n.lower() for n in all_names],
        n=max_suggestions,
        cutoff=0.5,  # 0.0–1.0; lower cutoff = more suggestions
    )

    # Map back to original-case names
    suggestions: List[str] = []
    lower_to_original = {n.lower(): n for n in all_names}
    for m in matches:
        orig = lower_to_original.get(m)
        if orig and orig not in suggestions:
            suggestions.append(orig)

    return suggestions


# ---------- Functions (same as MCP tools) ----------

def list_eateries() -> str:
    """
    List all Cornell eateries from now.dining.cornell.edu.

    Returns a simple text list like:
      Morrison Dining — North Campus
      North Star Dining Room — Appel Commons
      ...
    """
    try:
        data = fetch_eateries_data()
    except Exception as e:
        return f"Error fetching eateries data: {type(e).__name__}: {e!r}"

    eateries = extract_eateries_list(data)
    if not eateries:
        # Show a bit of structure so you can debug if needed
        snippet = json.dumps(data, indent=2)[:1000]
        return (
            "Could not find an 'eateries' list in the JSON.\n\n"
            "Top-level structure snippet:\n"
            f"{snippet}"
        )

    lines: List[str] = []
    for e in eateries:
        name = _eatery_display_name(e)
        # Try a few possible location-ish fields
        loc = (
            e.get("campusArea")
            or e.get("location")
            or e.get("building")
            or ""
        )
        if loc:
            lines.append(f"{name} — {loc}")
        else:
            lines.append(name)

    return "\n".join(lines)


def get_eatery_raw(eatery_name: str) -> str:
    """
    Return the raw JSON for a single eatery, pretty-printed.

    Args:
        eatery_name: Name or partial / approximate name of an eatery, e.g.:
                     'Morrison Dining', 'North Star', 'Okensheild', etc.
                     Typos will be fuzzy-matched to the closest eatery.
    """
    try:
        data = fetch_eateries_data()
    except Exception as e:
        return f"Error fetching eateries data: {type(e).__name__}: {e!r}"

    eateries = extract_eateries_list(data)
    if not eateries:
        snippet = json.dumps(data, indent=2)[:1000]
        return (
            "Could not find an 'eateries' list in the JSON.\n\n"
            "Top-level structure snippet:\n"
            f"{snippet}"
        )

    # 1) Exact or partial match
    eatery = find_eatery_exact_or_partial(eateries, eatery_name)

    # 2) If that fails, try fuzzy matching
    used_fuzzy = False
    similarity = 0.0
    if not eatery:
        eatery, similarity = fuzzy_best_eatery(eateries, eatery_name)
        used_fuzzy = eatery is not None

    # Decide whether the fuzzy match is "good enough" to auto-accept
    MIN_ACCEPTABLE_SIMILARITY = 0.7  # tweak if you want stricter/looser

    if not eatery or (used_fuzzy and similarity < MIN_ACCEPTABLE_SIMILARITY):
        # No good match; return suggestions instead.
        names = fuzzy_suggestions(eateries, eatery_name, max_suggestions=5)
        if names:
            suggestions_str = "\n".join(f"- {n}" for n in names)
            return (
                f"Could not find an eatery matching '{eatery_name}'.\n\n"
                "Did you mean:\n"
                f"{suggestions_str}"
            )
        else:
            # Fallback: show some available names
            all_names = [
                _eatery_display_name(e) for e in eateries
            ]
            preview = ", ".join(all_names[:20])
            return (
                f"Could not find an eatery matching '{eatery_name}'.\n\n"
                f"Some available eateries include:\n{preview}"
            )

    # We have an eatery; if fuzzy, mention what we matched to
    pretty = json.dumps(eatery, indent=2)
    header = ""
    if used_fuzzy:
        matched_name = _eatery_display_name(eatery)
        header = (
            f"[info] Interpreted '{eatery_name}' as '{matched_name}' "
            f"(similarity={similarity:.2f}).\n\n"
        )

    # Truncate long payloads
    max_len = 10000
    if len(pretty) > max_len:
        pretty = pretty[:max_len] + "\n...\n[truncated]"

    return header + pretty


# ---------- Pretty printing functions ----------

def print_eateries_list() -> None:
    """Pretty print all eateries."""
    print("\n" + "=" * 80)
    print("ALL CORNELL EATERIES")
    print("=" * 80 + "\n")
    
    result = list_eateries()
    print(result)
    
    print("\n" + "=" * 80 + "\n")


def print_eatery_raw(eatery_name: str) -> None:
    """Pretty print raw eatery data."""
    print("\n" + "=" * 80)
    print(f"EATERY DETAILS: {eatery_name}")
    print("=" * 80 + "\n")
    
    result = get_eatery_raw(eatery_name)
    print(result)
    
    print("\n" + "=" * 80 + "\n")


# ---------- Main test function ----------

def main():
    """Run all API tests and print results."""
    print("\n" + "🍽️  CORNELL EATERIES API TEST SCRIPT" + "\n")
    print(f"API URL: {EATERIES_URL}")
    print()
    
    try:
        # Test 1: List all eateries
        print(" Testing: list_eateries()")
        print_eateries_list()
        
        # Test 2: Get specific eatery (examples)
        test_names = [
            "Morrison Dining",
            "North Star",
            "Okenshields",  # Test fuzzy matching with common misspelling
        ]
        
        for name in test_names:
            print(f" Testing: get_eatery_raw(eatery_name='{name}')")
            print_eatery_raw(name)
        
        print("✅ All tests completed!")
        
    except Exception as e:
        print(f"\n❌ Error during testing: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
