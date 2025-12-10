"""
Integration tests.

"""

import os
import pytest

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cornell_gym import (
    get_all_gyms,
    get_hourly_average_capacity,
    list_facilities,
)


@pytest.mark.integration
@pytest.mark.slow
class TestIntegration:
    """Integration tests with actual API calls."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup for integration tests."""
        
        self.token = os.environ.get("UPLIFT_TOKEN")
        

    def test_get_all_gyms_real_api(self):
        """Test get_all_gyms with real API call (works without token)."""
        
        result = get_all_gyms(token=self.token)
        
        # Basic assertions
        assert isinstance(result, list)
        
        
        if result:
            gym = result[0]
            assert "id" in gym
            assert "name" in gym
            # Verify timestamps are normalized to strings
            if "facilities" in gym and gym["facilities"]:
                facility = gym["facilities"][0]
                if "hours" in facility and facility["hours"]:
                    hour = facility["hours"][0]
                    if "startTime" in hour:
                        assert isinstance(hour["startTime"], str)

    def test_get_all_gyms_structure_validation(self):
        """Test that get_all_gyms returns properly structured data."""
        result = get_all_gyms(token=self.token)
        
        if not result:
            pytest.skip("No gyms returned from API")
        
        # Verify all required fields exist
        for gym in result:
            assert "id" in gym or gym.get("id") is not None
            assert "name" in gym or gym.get("name") is not None
            
            # Verify facilities structure if present
            if "facilities" in gym:
                for facility in gym["facilities"]:
                    if "hours" in facility:
                        for hour in facility["hours"]:
                            # All times should be strings
                            if "startTime" in hour and hour["startTime"] is not None:
                                assert isinstance(hour["startTime"], str)
                            if "endTime" in hour and hour["endTime"] is not None:
                                assert isinstance(hour["endTime"], str)
            
            # Verify classes structure if present
            if "classes" in gym:
                for class_entry in gym["classes"]:
                    # startTime and endTime can be None or strings
                    if "startTime" in class_entry and class_entry["startTime"] is not None:
                        assert isinstance(class_entry["startTime"], str)
                    if "endTime" in class_entry and class_entry["endTime"] is not None:
                        assert isinstance(class_entry["endTime"], str)

    def test_list_facilities_real_api(self):
        """Test list_facilities with real API call."""
        result = list_facilities(token=self.token)
        
        assert isinstance(result, list)
        
        
        if result:
            facility = result[0]
            assert "facilityId" in facility
            assert "facilityName" in facility
            assert "gymId" in facility
            assert "gymName" in facility

    def test_list_facilities_completeness(self):
        """Test that list_facilities returns all facilities from all gyms."""
        facilities = list_facilities(token=self.token)
        gyms = get_all_gyms(token=self.token)
        
        if not facilities or not gyms:
            pytest.skip("No data returned from API")
        
        # Count facilities in gyms
        total_facilities_in_gyms = sum(
            len(g.get("facilities", [])) for g in gyms
        )
        
        # Should match 
        assert len(facilities) == total_facilities_in_gyms

    def test_get_capacity_real_api(self):
        """Test get_hourly_average_capacity with real API call."""
        # First, get facilities to find a valid facility_id
        facilities = list_facilities(token=self.token)
        
        if not facilities:
            pytest.skip("No facilities available for testing")
        
        facility_id = facilities[0]["facilityId"]
        result = get_hourly_average_capacity(facility_id, token=self.token)
        
        if not result and not self.token:
            pytest.skip("Capacity endpoint may require authentication")
        
        assert isinstance(result, list)
        
        # If we got results, verify structure and normalization
        if result:
            capacity = result[0]
            assert "averagePercent" in capacity
            assert "hourOfDay" in capacity
            assert "dayOfWeek" in capacity
            # Verify dayOfWeek is normalized to int
            assert isinstance(capacity["dayOfWeek"], int)
            assert 0 <= capacity["dayOfWeek"] <= 6

    def test_get_capacity_multiple_facilities(self):
        """Test capacity retrieval for multiple facilities."""
        facilities = list_facilities(token=self.token)
        
        if len(facilities) < 2:
            pytest.skip("Need at least 2 facilities for this test")
        
        tested_count = 0
        for facility in facilities[:5]: 
            facility_id = facility["facilityId"]
            try:
                result = get_hourly_average_capacity(facility_id, token=self.token)
                
                # If we got results, verify structure
                if result:
                    assert isinstance(result, list)
                    
                    # Verify all capacity points are normalized
                    for point in result:
                        assert isinstance(point.get("dayOfWeek"), int)
                        assert 0 <= point["dayOfWeek"] <= 6
                        assert 0 <= point.get("hourOfDay", 0) <= 23
                        assert 0 <= point.get("averagePercent", 0) <= 100
                    
                    tested_count += 1
                    if tested_count >= 2:
                        break  # Got enough valid tests
            except RuntimeError as e:
                # Skip invalid facility IDs
                if "Invalid facility ID" in str(e):
                    continue
                raise
        
        if tested_count == 0:
            pytest.skip("No facilities with capacity data available")

    def test_get_capacity_invalid_facility_id(self):
        """Test capacity retrieval with invalid facility ID."""
        # facility ID that likely doesn't exist
        invalid_id = 999999
        
        # API returns an error for invalid IDs, which is expected
        try:
            result = get_hourly_average_capacity(invalid_id, token=self.token)
            # If it returns empty list, that's also acceptable
            assert isinstance(result, list)
        except RuntimeError as e:
            # API returns error for invalid IDs - this is expected behavior
            assert "Invalid facility ID" in str(e) or "error" in str(e).lower()

    def test_token_authentication(self):
        """Test that token authentication works correctly."""
        if not self.token:
            pytest.skip("Need token to test authentication")
        
        # Test with token
        result_with_token = get_all_gyms(token=self.token)
        assert isinstance(result_with_token, list)
        
        # Test without token (if API allows)
        try:
            result_without_token = get_all_gyms(token=None)
            # If it works, verify structure
            if result_without_token:
                assert isinstance(result_without_token, list)
        except Exception:
            # If it fails, that's expected for protected endpoints
            pass

    def test_data_consistency(self):
        """Test that data is consistent across multiple calls."""
        # Call twice and verify results are consistent
        result1 = get_all_gyms(token=self.token)
        result2 = get_all_gyms(token=self.token)
        
        if not result1 or not result2:
            pytest.skip("No data returned from API")
        
        # Should have same number of gyms
        assert len(result1) == len(result2)
        
        # Gym IDs should match
        ids1 = {g.get("id") for g in result1}
        ids2 = {g.get("id") for g in result2}
        assert ids1 == ids2

    def test_normalization_consistency(self):
        """Test that normalization is applied consistently."""
        gyms = get_all_gyms(token=self.token)
        
        if not gyms:
            pytest.skip("No gyms returned from API")
        
        # Check all timestamps are strings
        for gym in gyms:
            for facility in gym.get("facilities", []):
                for hour in facility.get("hours", []):
                    if "startTime" in hour:
                        assert isinstance(hour["startTime"], str), \
                            f"startTime should be string, got {type(hour['startTime'])}"
                    if "endTime" in hour:
                        assert isinstance(hour["endTime"], str), \
                            f"endTime should be string, got {type(hour['endTime'])}"
            
            for class_entry in gym.get("classes", []):
                # startTime and endTime can be None or strings
                if "startTime" in class_entry and class_entry["startTime"] is not None:
                    assert isinstance(class_entry["startTime"], str), \
                        f"startTime should be string or None, got {type(class_entry['startTime'])}"
                if "endTime" in class_entry and class_entry["endTime"] is not None:
                    assert isinstance(class_entry["endTime"], str), \
                        f"endTime should be string or None, got {type(class_entry['endTime'])}"
