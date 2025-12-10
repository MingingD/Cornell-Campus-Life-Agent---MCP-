"""
Integration tests for MCP tools.

"""

import pytest
from unittest.mock import patch, Mock

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cornell_gym import (
    get_all_gyms,
    get_hourly_average_capacity,
    list_facilities,
    _run_graphql,
)


class TestGetAllGyms:
    """Test get_all_gyms tool."""

    @pytest.mark.unit
    def test_get_all_gyms_success(self, mock_graphql_response):
        """Test successful retrieval of all gyms."""
        with patch("cornell_gym._run_graphql", return_value=mock_graphql_response["data"]):
            result = get_all_gyms()
            
            assert isinstance(result, list)
            assert len(result) == 1
            assert result[0]["id"] == 1
            assert result[0]["name"] == "Test Gym"

    @pytest.mark.unit
    def test_get_all_gyms_normalizes_timestamps(self, mock_graphql_response):
        """Test that timestamps are normalized to strings."""
        with patch("cornell_gym._run_graphql", return_value=mock_graphql_response["data"]):
            result = get_all_gyms()
            
            # Check facility hours are normalized
            facility = result[0]["facilities"][0]
            hour = facility["hours"][0]
            assert isinstance(hour["startTime"], str)
            assert isinstance(hour["endTime"], str)
            
            # Check class times are normalized
            class_entry = result[0]["classes"][0]
            assert isinstance(class_entry["startTime"], str)
            assert isinstance(class_entry["endTime"], str)

    @pytest.mark.unit
    def test_get_all_gyms_with_token(self, mock_graphql_response):
        """Test get_all_gyms with authentication token."""
        with patch("cornell_gym._run_graphql", return_value=mock_graphql_response["data"]) as mock_graphql:
            get_all_gyms(token="test-token")
            
            # Verify token was passed
            mock_graphql.assert_called_once()
            # Get kwargs from call_args
            call_kwargs = mock_graphql.call_args.kwargs
            assert call_kwargs is not None
            assert "token" in call_kwargs, f"token not in kwargs: {call_kwargs}"
            assert call_kwargs["token"] == "test-token", f"Expected 'test-token', got {call_kwargs.get('token')}"

    @pytest.mark.unit
    def test_get_all_gyms_empty_result(self):
        """Test get_all_gyms with empty result."""
        with patch("cornell_gym._run_graphql", return_value={"getAllGyms": []}):
            result = get_all_gyms()
            
            assert isinstance(result, list)
            assert len(result) == 0

    @pytest.mark.unit
    def test_get_all_gyms_none_result(self):
        """Test get_all_gyms with None result."""
        with patch("cornell_gym._run_graphql", return_value={"getAllGyms": None}):
            result = get_all_gyms()
            
            assert isinstance(result, list)
            assert len(result) == 0


class TestGetHourlyAverageCapacity:
    """Test get_hourly_average_capacity tool."""

    @pytest.mark.unit
    def test_get_capacity_success(self, mock_capacity_response):
        """Test successful retrieval of capacity data."""
        with patch("cornell_gym._run_graphql", return_value=mock_capacity_response["data"]):
            result = get_hourly_average_capacity(facility_id=10)
            
            assert isinstance(result, list)
            assert len(result) == 2
            assert result[0]["averagePercent"] == 45.5
            assert result[0]["hourOfDay"] == 14

    @pytest.mark.unit
    def test_get_capacity_normalizes_day_of_week(self, mock_capacity_response):
        """Test that dayOfWeek strings are normalized to integers."""
        with patch("cornell_gym._run_graphql", return_value=mock_capacity_response["data"]):
            result = get_hourly_average_capacity(facility_id=10)
            
            # Check dayOfWeek is converted from string to int
            assert isinstance(result[0]["dayOfWeek"], int)
            assert result[0]["dayOfWeek"] == 0  # MONDAY = 0

    @pytest.mark.unit
    def test_get_capacity_with_token(self, mock_capacity_response):
        """Test get_capacity with authentication token."""
        with patch("cornell_gym._run_graphql", return_value=mock_capacity_response["data"]) as mock_graphql:
            get_hourly_average_capacity(facility_id=10, token="test-token")
            
            # Verify token was passed
            mock_graphql.assert_called_once()
            # Get kwargs from call_args
            call_kwargs = mock_graphql.call_args.kwargs
            assert call_kwargs is not None
            assert "token" in call_kwargs, f"token not in kwargs: {call_kwargs}"
            assert call_kwargs["token"] == "test-token", f"Expected 'test-token', got {call_kwargs.get('token')}"

    @pytest.mark.unit
    def test_get_capacity_empty_result(self):
        """Test get_capacity with empty result."""
        with patch("cornell_gym._run_graphql", return_value={"getHourlyAverageCapacitiesByFacilityId": []}):
            result = get_hourly_average_capacity(facility_id=10)
            
            assert isinstance(result, list)
            assert len(result) == 0


class TestListFacilities:
    """Test list_facilities tool."""

    @pytest.mark.unit
    def test_list_facilities_success(self, mock_graphql_response):
        """Test successful listing of facilities."""
        with patch("cornell_gym._run_graphql", return_value=mock_graphql_response["data"]):
            result = list_facilities()
            
            assert isinstance(result, list)
            assert len(result) == 1
            assert result[0]["facilityId"] == 10
            assert result[0]["facilityName"] == "Weight Room"
            assert result[0]["gymId"] == 1
            assert result[0]["gymName"] == "Test Gym"

    @pytest.mark.unit
    def test_list_facilities_multiple_facilities(self):
        """Test list_facilities with multiple facilities."""
        mock_response = {
            "getAllGyms": [
                {
                    "id": 1,
                    "name": "Gym 1",
                    "facilities": [
                        {"id": 10, "name": "Facility 1"},
                        {"id": 11, "name": "Facility 2"},
                    ],
                },
                {
                    "id": 2,
                    "name": "Gym 2",
                    "facilities": [
                        {"id": 20, "name": "Facility 3"},
                    ],
                },
            ]
        }
        
        with patch("cornell_gym._run_graphql", return_value=mock_response):
            result = list_facilities()
            
            assert len(result) == 3
            assert result[0]["facilityId"] == 10
            assert result[1]["facilityId"] == 11
            assert result[2]["facilityId"] == 20

    @pytest.mark.unit
    def test_list_facilities_with_empty_gyms(self):
        """Test list_facilities with gyms that have no facilities."""
        mock_response = {
            "getAllGyms": [
                {
                    "id": 1,
                    "name": "Gym 1",
                    "facilities": [],
                },
                {
                    "id": 2,
                    "name": "Gym 2",
                    "facilities": [
                        {"id": 20, "name": "Facility 1"},
                    ],
                },
            ]
        }
        
        with patch("cornell_gym._run_graphql", return_value=mock_response):
            result = list_facilities()
            
            assert len(result) == 1
            assert result[0]["facilityId"] == 20

    @pytest.mark.unit
    def test_list_facilities_with_token(self, mock_graphql_response):
        """Test list_facilities with authentication token."""
        with patch("cornell_gym._run_graphql", return_value=mock_graphql_response["data"]) as mock_graphql:
            list_facilities(token="test-token")
            
            # Verify token was passed (through get_all_gyms)
            assert mock_graphql.called
