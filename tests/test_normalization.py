"""
Unit tests for data normalization functions, also helper functions.

"""

import pytest
from datetime import datetime



import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cornell_gym import (
    _convert_timestamp_to_string,
    _convert_day_of_week_to_int,
    _normalize_gym_data,
    _normalize_capacity_data,
)


class TestTimestampConversion:
    """Test timestamp to string conversion."""

    @pytest.mark.unit
    def test_convert_unix_timestamp(self):
        """Test converting Unix timestamp (int) to ISO string."""
        # Unix timestamp for 2021-01-01 00:00:00 UTC
        timestamp = 1609459200
        result = _convert_timestamp_to_string(timestamp)
        
        assert isinstance(result, str)
        assert "2021-01-01" in result

        assert len(result) >= 10  
        assert "2021" in result
        assert "01" in result  

    @pytest.mark.unit
    def test_convert_float_timestamp(self):
        """Test converting Unix timestamp (float) to ISO string."""
        timestamp = 1609459200.5
        result = _convert_timestamp_to_string(timestamp)
        
        assert isinstance(result, str)
        assert "2021-01-01" in result

    @pytest.mark.unit
    def test_already_string(self):
        """Test that already-string values are returned as-is."""
        value = "2021-01-01T00:00:00"
        result = _convert_timestamp_to_string(value)
        assert result == value

    @pytest.mark.unit
    def test_none_value(self):
        """Test that None values are handled correctly."""
        result = _convert_timestamp_to_string(None)
        assert result is None

    @pytest.mark.unit
    def test_invalid_timestamp(self):
        """Test handling of invalid timestamp values."""
        # Very large number that might cause overflow
        result = _convert_timestamp_to_string(999999999999999)
        # Should return a string representation
        assert isinstance(result, str)


class TestDayOfWeekConversion:
    """Test day-of-week string to integer conversion."""

    @pytest.mark.unit
    def test_convert_monday(self):
        """Test converting 'MONDAY' to 0."""
        assert _convert_day_of_week_to_int("MONDAY") == 0
        assert _convert_day_of_week_to_int("monday") == 0
        assert _convert_day_of_week_to_int("Monday") == 0

    @pytest.mark.unit
    def test_convert_all_days(self):
        """Test converting all day names to correct integers."""
        day_map = {
            "MONDAY": 0,
            "TUESDAY": 1,
            "WEDNESDAY": 2,
            "THURSDAY": 3,
            "FRIDAY": 4,
            "SATURDAY": 5,
            "SUNDAY": 6,
        }
        for day_name, expected_int in day_map.items():
            assert _convert_day_of_week_to_int(day_name) == expected_int
            assert _convert_day_of_week_to_int(day_name.lower()) == expected_int

    @pytest.mark.unit
    def test_already_integer(self):
        """Test that already-integer values are returned as-is."""
        assert _convert_day_of_week_to_int(0) == 0
        assert _convert_day_of_week_to_int(3) == 3
        assert _convert_day_of_week_to_int(6) == 6

    @pytest.mark.unit
    def test_integer_string(self):
        """Test converting integer strings to integers."""
        assert _convert_day_of_week_to_int("0") == 0
        assert _convert_day_of_week_to_int("3") == 3

    @pytest.mark.unit
    def test_none_value(self):
        """Test that None values are handled correctly."""
        assert _convert_day_of_week_to_int(None) is None

    @pytest.mark.unit
    def test_invalid_day_name(self):
        """Test handling of invalid day names."""
        # Should return None for invalid input
        result = _convert_day_of_week_to_int("INVALID_DAY")
        assert result is None


class TestGymDataNormalization:
    """Test gym data normalization."""

    @pytest.mark.unit
    def test_normalize_facility_hours(self, sample_gym_data):
        """Test that facility hours timestamps are converted."""
        normalized = _normalize_gym_data(sample_gym_data)
        
        # Check facility hours
        facility = normalized["facilities"][0]
        hour = facility["hours"][0]
        
        assert isinstance(hour["startTime"], str)
        assert isinstance(hour["endTime"], str)
        assert "2021-01-01" in hour["startTime"]

    @pytest.mark.unit
    def test_normalize_class_times(self, sample_gym_data):
        """Test that class times are converted."""
        normalized = _normalize_gym_data(sample_gym_data)
        
        # Check class times
        class_entry = normalized["classes"][0]
        
        assert isinstance(class_entry["startTime"], str)
        assert isinstance(class_entry["endTime"], str)
        assert "2021-01-01" in class_entry["startTime"]

    @pytest.mark.unit
    def test_preserves_other_fields(self, sample_gym_data):
        """Test that other fields are preserved unchanged."""
        normalized = _normalize_gym_data(sample_gym_data)
        
        assert normalized["id"] == sample_gym_data["id"]
        assert normalized["name"] == sample_gym_data["name"]
        assert normalized["amenities"] == sample_gym_data["amenities"]

    @pytest.mark.unit
    def test_empty_facilities(self):
        """Test normalization with empty facilities list."""
        gym_data = {
            "id": 1,
            "name": "Test Gym",
            "facilities": [],
            "classes": [],
        }
        normalized = _normalize_gym_data(gym_data)
        
        assert normalized["facilities"] == []
        assert normalized["classes"] == []

    @pytest.mark.unit
    def test_missing_fields(self):
        """Test normalization with missing optional fields."""
        gym_data = {
            "id": 1,
            "name": "Test Gym",
        }
        normalized = _normalize_gym_data(gym_data)
        
        assert normalized["id"] == 1
        assert normalized["name"] == "Test Gym"


class TestCapacityDataNormalization:
    """Test capacity data normalization."""

    @pytest.mark.unit
    def test_normalize_day_of_week(self, sample_capacity_data):
        """Test that dayOfWeek string is converted to integer."""
        normalized = _normalize_capacity_data(sample_capacity_data)
        
        assert isinstance(normalized["dayOfWeek"], int)
        assert normalized["dayOfWeek"] == 0  # MONDAY = 0

    @pytest.mark.unit
    def test_preserves_other_fields(self, sample_capacity_data):
        """Test that other fields are preserved unchanged."""
        normalized = _normalize_capacity_data(sample_capacity_data)
        
        assert normalized["averagePercent"] == 45.5
        assert normalized["hourOfDay"] == 14

    @pytest.mark.unit
    def test_missing_day_of_week(self):
        """Test normalization with missing dayOfWeek field."""
        capacity_data = {
            "averagePercent": 50.0,
            "hourOfDay": 12,
        }
        normalized = _normalize_capacity_data(capacity_data)
        
        assert normalized["averagePercent"] == 50.0
        assert normalized["hourOfDay"] == 12
        assert "dayOfWeek" not in normalized
