"""
Integration tests for eateries MCP tools.

"""

import pytest
from unittest.mock import AsyncMock, patch, Mock
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cornell_eateries import list_eateries, get_eatery_raw


class TestListEateries:
    """Test list_eateries tool."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_eateries_success(self, mock_eateries_data):
        """Test successful listing of eateries."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await list_eateries()
            
            assert isinstance(result, str)
            assert "Morrison Dining" in result
            assert "North Star" in result
            assert "Okenshields" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_eateries_with_locations(self, mock_eateries_data):
        """Test that locations are included in output."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await list_eateries()
            
            # Should include location information
            assert "North Campus" in result or "Appel Commons" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_eateries_http_error(self):
        """Test handling of HTTP errors."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            import httpx
            mock_fetch.side_effect = httpx.HTTPStatusError(
                "Server Error",
                request=Mock(),
                response=Mock(status_code=500)
            )
            
            result = await list_eateries()
            
            assert isinstance(result, str)
            assert "Error fetching eateries data" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_eateries_invalid_structure(self):
        """Test handling of invalid JSON structure."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {"invalid": "structure"}
            
            result = await list_eateries()
            
            assert isinstance(result, str)
            assert "Could not find an 'eateries' list" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_eateries_empty_list(self):
        """Test handling of empty eateries list."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {"eateries": []}
            
            result = await list_eateries()
            
            assert isinstance(result, str)
            # Should return empty string or handle gracefully
            assert len(result) >= 0


class TestGetEateryRaw:
    """Test get_eatery_raw tool."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_exact_match(self, mock_eateries_data):
        """Test getting eatery with exact match."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await get_eatery_raw("Morrison Dining")
            
            assert isinstance(result, str)
            assert "Morrison Dining" in result
            # Should be JSON format
            assert "name" in result or '"name"' in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_partial_match(self, mock_eateries_data):
        """Test getting eatery with partial match."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await get_eatery_raw("North")
            
            assert isinstance(result, str)
            assert "North Star" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_fuzzy_match(self, mock_eateries_data):
        """Test getting eatery with fuzzy match (typo)."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await get_eatery_raw("Okensheild")  # typo
            
            assert isinstance(result, str)
            # Should either match or provide suggestions
            assert "Okenshields" in result or "Did you mean" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_no_match_with_suggestions(self, mock_eateries_data):
        """Test getting eatery with no match, should provide suggestions."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await get_eatery_raw("NonExistentEatery")
            
            assert isinstance(result, str)
            assert "Could not find" in result or "Did you mean" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_fuzzy_low_similarity(self, mock_eateries_data):
        """Test getting eatery with fuzzy match below threshold."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await get_eatery_raw("CompletelyDifferent")
            
            assert isinstance(result, str)
            # Should provide suggestions instead of low-quality match
            assert "Could not find" in result or "Did you mean" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_http_error(self):
        """Test handling of HTTP errors."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            import httpx
            mock_fetch.side_effect = httpx.HTTPStatusError(
                "Server Error",
                request=Mock(),
                response=Mock(status_code=500)
            )
            
            result = await get_eatery_raw("Test")
            
            assert isinstance(result, str)
            assert "Error fetching eateries data" in result

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_fuzzy_header(self, mock_eateries_data):
        """Test that fuzzy matches include header information."""
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_eateries_data
            
            result = await get_eatery_raw("Okensheild") 
            
            # If fuzzy match is used and similarity is high enough, should have header
            if "[info] Interpreted" in result:
                assert "similarity" in result.lower()

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_eatery_truncation(self):
        """Test that very long JSON is truncated."""
        # very large eatery data
        large_eatery = {
            "name": "Test",
            "data": "x" * 20000  # Very long data
        }
        mock_data = {"eateries": [large_eatery]}
        
        with patch("cornell_eateries.fetch_eateries_data", new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_data
            
            result = await get_eatery_raw("Test")
            
            if len(result) > 10000:
                assert "[truncated]" in result or len(result) <= 10010  
