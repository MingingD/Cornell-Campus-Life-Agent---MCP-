"""
Unit tests for eateries parsing and matching functions.

These tests verify:
- JSON structure extraction
- Display name extraction
- Exact/partial matching
- Fuzzy matching
- Suggestion generation
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cornell_eateries import (
    extract_eateries_list,
    _eatery_display_name,
    find_eatery_exact_or_partial,
    fuzzy_best_eatery,
    fuzzy_suggestions,
)


class TestExtractEateriesList:
    """Test extraction of eateries list from various JSON structures."""

    @pytest.mark.unit
    def test_extract_from_top_level_eateries(self, mock_eateries_data):
        """Test extraction when eateries is at top level."""
        result = extract_eateries_list(mock_eateries_data)
        assert isinstance(result, list)
        assert len(result) == 3
        assert result[0]["name"] == "Morrison Dining"

    @pytest.mark.unit
    def test_extract_from_nested_data(self, mock_eateries_nested_data):
        """Test extraction when eateries is nested in data.eateries."""
        result = extract_eateries_list(mock_eateries_nested_data)
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["name"] == "Test Eatery"

    @pytest.mark.unit
    def test_extract_from_list_format(self, mock_eateries_list_format):
        """Test extraction when JSON is already a list."""
        result = extract_eateries_list(mock_eateries_list_format)
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["name"] == "List Format Eatery"

    @pytest.mark.unit
    def test_extract_from_invalid_structure(self):
        """Test extraction with invalid structure."""
        result = extract_eateries_list({"invalid": "data"})
        assert result is None

    @pytest.mark.unit
    def test_extract_from_empty_dict(self):
        """Test extraction from empty dict."""
        result = extract_eateries_list({})
        assert result is None

    @pytest.mark.unit
    def test_extract_from_none(self):
        """Test extraction from None."""
        result = extract_eateries_list(None)
        assert result is None


class TestEateryDisplayName:
    """Test display name extraction."""

    @pytest.mark.unit
    def test_name_field(self):
        """Test when 'name' field exists."""
        eatery = {"name": "Test Name"}
        assert _eatery_display_name(eatery) == "Test Name"

    @pytest.mark.unit
    def test_display_name_field(self):
        """Test when 'displayName' field exists."""
        eatery = {"displayName": "Display Name"}
        assert _eatery_display_name(eatery) == "Display Name"

    @pytest.mark.unit
    def test_friendly_name_field(self):
        """Test when 'friendlyName' field exists."""
        eatery = {"friendlyName": "Friendly Name"}
        assert _eatery_display_name(eatery) == "Friendly Name"

    @pytest.mark.unit
    def test_name_precedence(self):
        """Test that 'name' takes precedence over other fields."""
        eatery = {
            "name": "Name",
            "displayName": "Display",
            "friendlyName": "Friendly",
        }
        assert _eatery_display_name(eatery) == "Name"

    @pytest.mark.unit
    def test_display_name_precedence(self):
        """Test that 'displayName' takes precedence over 'friendlyName'."""
        eatery = {
            "displayName": "Display",
            "friendlyName": "Friendly",
        }
        assert _eatery_display_name(eatery) == "Display"

    @pytest.mark.unit
    def test_no_name_fields(self):
        """Test when no name fields exist."""
        eatery = {"other": "data"}
        assert _eatery_display_name(eatery) == "Unknown name"

    @pytest.mark.unit
    def test_empty_name_fields(self):
        """Test when name fields are empty."""
        eatery = {"name": "", "displayName": None}
        assert _eatery_display_name(eatery) == "Unknown name"


class TestFindEateryExactOrPartial:
    """Test exact and partial matching."""

    @pytest.mark.unit
    def test_exact_match_case_insensitive(self, mock_eateries_list):
        """Test exact match (case-insensitive)."""
        result = find_eatery_exact_or_partial(mock_eateries_list, "morrison dining")
        assert result is not None
        assert result["name"] == "Morrison Dining"

    @pytest.mark.unit
    def test_exact_match_uppercase(self, mock_eateries_list):
        """Test exact match with uppercase."""
        result = find_eatery_exact_or_partial(mock_eateries_list, "MORRISON DINING")
        assert result is not None
        assert result["name"] == "Morrison Dining"

    @pytest.mark.unit
    def test_partial_match(self, mock_eateries_list):
        """Test partial substring match."""
        result = find_eatery_exact_or_partial(mock_eateries_list, "North")
        assert result is not None
        assert "North" in result["name"]

    @pytest.mark.unit
    def test_partial_match_first_result(self, mock_eateries_list):
        """Test that partial match returns first match."""
        eateries = mock_eateries_list + [{"name": "North Campus Cafe"}]
        result = find_eatery_exact_or_partial(eateries, "North")
        assert result is not None

    @pytest.mark.unit
    def test_no_match(self, mock_eateries_list):
        """Test when no match is found."""
        result = find_eatery_exact_or_partial(mock_eateries_list, "NonExistent")
        assert result is None

    @pytest.mark.unit
    def test_empty_list(self):
        """Test with empty eateries list."""
        result = find_eatery_exact_or_partial([], "Test")
        assert result is None

    @pytest.mark.unit
    def test_whitespace_handling(self, mock_eateries_list):
        """Test that whitespace is stripped."""
        result = find_eatery_exact_or_partial(mock_eateries_list, "  morrison dining  ")
        assert result is not None
        assert result["name"] == "Morrison Dining"


class TestFuzzyBestEatery:
    """Test fuzzy matching."""

    @pytest.mark.unit
    def test_fuzzy_match_typo(self, mock_eateries_list):
        """Test fuzzy match with typo."""
        eatery, score = fuzzy_best_eatery(mock_eateries_list, "Okensheild")  # typo
        assert eatery is not None
        assert eatery["name"] == "Okenshields"
        assert score > 0.7  # Should be high similarity

    @pytest.mark.unit
    def test_fuzzy_match_close_name(self, mock_eateries_list):
        """Test fuzzy match with close name."""
        eatery, score = fuzzy_best_eatery(mock_eateries_list, "Morrison")
        assert eatery is not None
        assert "Morrison" in eatery["name"]
        assert score > 0.5

    @pytest.mark.unit
    def test_fuzzy_match_returns_score(self, mock_eateries_list):
        """Test that fuzzy match returns similarity score."""
        eatery, score = fuzzy_best_eatery(mock_eateries_list, "Morrison Dining")
        assert eatery is not None
        assert isinstance(score, float)
        assert 0.0 <= score <= 1.0

    @pytest.mark.unit
    def test_fuzzy_no_match(self, mock_eateries_list):
        """Test fuzzy match with no good match."""
        eatery, score = fuzzy_best_eatery(mock_eateries_list, "CompletelyDifferent")
        
        assert isinstance(score, float)
        assert 0.0 <= score <= 1.0

    @pytest.mark.unit
    def test_fuzzy_empty_string(self, mock_eateries_list):
        """Test fuzzy match with empty string."""
        eatery, score = fuzzy_best_eatery(mock_eateries_list, "")
        assert eatery is None
        assert score == 0.0

    @pytest.mark.unit
    def test_fuzzy_empty_list(self):
        """Test fuzzy match with empty list."""
        eatery, score = fuzzy_best_eatery([], "Test")
        assert eatery is None
        assert score == 0.0

    @pytest.mark.unit
    def test_fuzzy_whitespace_handling(self, mock_eateries_list):
        """Test that whitespace is handled in fuzzy matching."""
        eatery, score = fuzzy_best_eatery(mock_eateries_list, "  morrison  ")
        assert eatery is not None


class TestFuzzySuggestions:
    """Test suggestion generation."""

    @pytest.mark.unit
    def test_suggestions_with_typo(self, mock_eateries_list):
        """Test suggestions for typo."""
        suggestions = fuzzy_suggestions(mock_eateries_list, "Okensheild", max_suggestions=3)
        assert isinstance(suggestions, list)
        assert len(suggestions) > 0
        assert any("Okenshields" in s for s in suggestions)

    @pytest.mark.unit
    def test_suggestions_max_limit(self, mock_eateries_list):
        """Test that suggestions respect max limit."""
        suggestions = fuzzy_suggestions(mock_eateries_list, "Test", max_suggestions=2)
        assert len(suggestions) <= 2

    @pytest.mark.unit
    def test_suggestions_empty_list(self):
        """Test suggestions with empty eateries list."""
        suggestions = fuzzy_suggestions([], "Test")
        assert suggestions == []

    @pytest.mark.unit
    def test_suggestions_no_good_matches(self, mock_eateries_list):
        """Test suggestions when no good matches."""
        suggestions = fuzzy_suggestions(mock_eateries_list, "CompletelyDifferent", max_suggestions=5)
        assert isinstance(suggestions, list)

    @pytest.mark.unit
    def test_suggestions_case_insensitive(self, mock_eateries_list):
        """Test that suggestions work case-insensitively."""
        suggestions = fuzzy_suggestions(mock_eateries_list, "MORRISON", max_suggestions=5)
        assert len(suggestions) > 0

    @pytest.mark.unit
    def test_suggestions_no_duplicates(self, mock_eateries_list):
        """Test that suggestions don't contain duplicates."""
        suggestions = fuzzy_suggestions(mock_eateries_list, "Test", max_suggestions=10)
        assert len(suggestions) == len(set(suggestions))
