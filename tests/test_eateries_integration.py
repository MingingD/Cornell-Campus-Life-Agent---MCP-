"""
Integration tests for API calls.

"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cornell_eateries import list_eateries, get_eatery_raw


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.asyncio
class TestEateriesIntegration:
    """Integration tests with actual API calls."""

    async def test_list_eateries_real_api(self):
        """Test list_eateries with real API call."""
        result = await list_eateries()
        
        # Basic assertions
        assert isinstance(result, str)
        assert len(result) > 0
        

        lines = result.split("\n")
        assert len(lines) > 0

    async def test_get_eatery_real_api(self):
        """Test get_eatery_raw with real API call."""
        # Try with a common eatery name
        result = await get_eatery_raw("Morrison")
        
        assert isinstance(result, str)
        assert len(result) > 0
        
        # Should either have the eatery data or suggestions
        assert "Morrison" in result or "Did you mean" in result or "Could not find" in result

    async def test_get_eatery_fuzzy_real_api(self):
        """Test fuzzy matching with real API call."""
        # Test with a typo
        result = await get_eatery_raw("Okensheild")  # Common typo for Okenshields
        
        assert isinstance(result, str)
        # Should either match or provide suggestions
        assert len(result) > 0
