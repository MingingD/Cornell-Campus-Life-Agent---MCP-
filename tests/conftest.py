"""
Pytest configuration and shared fixtures for testing the gym MCP server.
"""

import os
from typing import Any, Dict, List
from unittest.mock import Mock, patch

import pytest


@pytest.fixture
def mock_graphql_response() -> Dict[str, Any]:
    """Sample GraphQL response for testing."""
    return {
        "data": {
            "getAllGyms": [
                {
                    "id": 1,
                    "name": "Test Gym",
                    "amenities": [{"type": "Locker Room"}],
                    "facilities": [
                        {
                            "id": 10,
                            "name": "Weight Room",
                            "activities": [{"needsReserve": False}],
                            "hours": [
                                {
                                    "startTime": 1609459200,  # Unix timestamp
                                    "endTime": 1609470000,
                                }
                            ],
                        }
                    ],
                    "classes": [
                        {
                            "class_": {"name": "Yoga"},
                            "startTime": 1609459200,
                            "endTime": 1609470000,
                        }
                    ],
                }
            ]
        }
    }


@pytest.fixture
def mock_capacity_response() -> Dict[str, Any]:
    """Sample capacity GraphQL response for testing."""
    return {
        "data": {
            "getHourlyAverageCapacitiesByFacilityId": [
                {
                    "averagePercent": 45.5,
                    "hourOfDay": 14,
                    "dayOfWeek": "MONDAY",  # String format from API
                },
                {
                    "averagePercent": 67.2,
                    "hourOfDay": 15,
                    "dayOfWeek": "MONDAY",
                },
            ]
        }
    }


@pytest.fixture
def mock_user_response() -> Dict[str, Any]:
    """Sample user GraphQL response for testing."""
    return {
        "data": {
            "getUserByNetId": [
                {
                    "id": 123,
                    "netId": "test123",
                    "name": "Test User",
                }
            ]
        }
    }


@pytest.fixture
def mock_graphql_error_response() -> Dict[str, Any]:
    """Sample GraphQL error response for testing."""
    return {
        "errors": [
            {
                "message": "Unauthorized",
                "path": ["getAllGyms"],
            }
        ]
    }


@pytest.fixture
def mock_env_token(monkeypatch):
    """Set a mock token in environment for testing."""
    monkeypatch.setenv("UPLIFT_TOKEN", "test-token-12345")
    yield "test-token-12345"
    monkeypatch.delenv("UPLIFT_TOKEN", raising=False)


@pytest.fixture
def clear_env_token(monkeypatch):
    """Ensure no token is set in environment."""
    monkeypatch.delenv("UPLIFT_TOKEN", raising=False)
    yield


@pytest.fixture
def sample_gym_data() -> Dict[str, Any]:
    """Sample gym data with Unix timestamps (as returned by API)."""
    return {
        "id": 1,
        "name": "Test Gym",
        "amenities": [{"type": "Locker Room"}],
        "facilities": [
            {
                "id": 10,
                "name": "Weight Room",
                "activities": [{"needsReserve": False}],
                "hours": [
                    {
                        "startTime": 1609459200,  # 2021-01-01 00:00:00 UTC
                        "endTime": 1609470000,    # 2021-01-01 03:00:00 UTC
                    }
                ],
            }
        ],
        "classes": [
            {
                "class_": {"name": "Yoga"},
                "startTime": 1609459200,
                "endTime": 1609470000,
            }
        ],
    }


@pytest.fixture
def sample_capacity_data() -> Dict[str, Any]:
    """Sample capacity data with string dayOfWeek (as returned by API)."""
    return {
        "averagePercent": 45.5,
        "hourOfDay": 14,
        "dayOfWeek": "MONDAY",  # String format from API
    }


# ---------- Eateries fixtures ----------

@pytest.fixture
def mock_eateries_data() -> Dict[str, Any]:
    """Sample eateries JSON data for testing."""
    return {
        "eateries": [
            {
                "name": "Morrison Dining",
                "displayName": "Morrison Dining",
                "campusArea": "North Campus",
                "location": "Morrison Hall",
            },
            {
                "name": "North Star Dining Room",
                "friendlyName": "North Star",
                "campusArea": "Appel Commons",
            },
            {
                "name": "Okenshields",
                "campusArea": "Willard Straight Hall",
            },
        ]
    }


@pytest.fixture
def mock_eateries_list() -> List[Dict[str, Any]]:
    """Sample eateries list for testing."""
    return [
        {
            "name": "Morrison Dining",
            "displayName": "Morrison Dining",
            "campusArea": "North Campus",
            "location": "Morrison Hall",
        },
        {
            "name": "North Star Dining Room",
            "friendlyName": "North Star",
            "campusArea": "Appel Commons",
        },
        {
            "name": "Okenshields",
            "campusArea": "Willard Straight Hall",
        },
    ]


@pytest.fixture
def mock_eateries_nested_data() -> Dict[str, Any]:
    """Sample eateries data with nested structure (data.eateries)."""
    return {
        "data": {
            "eateries": [
                {
                    "name": "Test Eatery",
                    "campusArea": "Test Location",
                }
            ]
        }
    }


@pytest.fixture
def mock_eateries_list_format() -> List[Dict[str, Any]]:
    """Sample eateries data where JSON is already a list."""
    return [
        {
            "name": "List Format Eatery",
            "campusArea": "Test",
        }
    ]
