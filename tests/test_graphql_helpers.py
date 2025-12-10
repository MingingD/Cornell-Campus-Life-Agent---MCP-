"""
Unit tests for GraphQL helper functions.

"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import requests

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cornell_gym import _headers, _run_graphql, SESSION


class TestHeaders:
    """Test header generation."""

    @pytest.mark.unit
    def test_headers_without_token(self, clear_env_token):
        """Test headers generation without token."""
        headers = _headers(None)
        
        assert "Content-Type" in headers
        assert headers["Content-Type"] == "application/json"
        assert "Authorization" not in headers

    @pytest.mark.unit
    def test_headers_with_token_param(self, clear_env_token):
        """Test headers generation with token parameter."""
        headers = _headers("test-token-123")
        
        assert "Content-Type" in headers
        assert headers["Content-Type"] == "application/json"
        assert "Authorization" in headers
        assert headers["Authorization"] == "Bearer test-token-123"

    @pytest.mark.unit
    def test_headers_with_env_token(self, mock_env_token):
        """Test headers generation with environment token."""
        
        with patch("cornell_gym.ENV_TOKEN", mock_env_token):
            headers = _headers(None)
            
            assert "Authorization" in headers
            assert headers["Authorization"] == f"Bearer {mock_env_token}"

    @pytest.mark.unit
    def test_headers_token_param_overrides_env(self, mock_env_token):
        """Test that token parameter overrides environment token."""
        headers = _headers("override-token")
        
        assert headers["Authorization"] == "Bearer override-token"


class TestGraphQLExecution:
    """Test GraphQL query execution."""

    @pytest.mark.unit
    def test_successful_query(self, mock_graphql_response):
        """Test successful GraphQL query execution."""
        with patch.object(SESSION, "post") as mock_post:
            # Mock successful response
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_graphql_response
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            query = "query { getAllGyms { id name } }"
            result = _run_graphql(query)
            
            assert "getAllGyms" in result
            assert len(result["getAllGyms"]) == 1
            assert result["getAllGyms"][0]["id"] == 1

    @pytest.mark.unit
    def test_query_with_variables(self, mock_graphql_response):
        """Test GraphQL query with variables."""
        with patch.object(SESSION, "post") as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_graphql_response
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            query = "query GetUser($netId: String!) { getUserByNetId(netId: $netId) { id } }"
            variables = {"netId": "test123"}
            result = _run_graphql(query, variables=variables)
            
            # Verify variables were passed
            call_kwargs = mock_post.call_args.kwargs
            assert call_kwargs is not None
            assert "json" in call_kwargs, f"json not in kwargs: {list(call_kwargs.keys())}"
            assert "variables" in call_kwargs["json"], f"variables not in json: {list(call_kwargs['json'].keys())}"
            assert call_kwargs["json"]["variables"]["netId"] == "test123"

    @pytest.mark.unit
    def test_query_with_token(self, mock_graphql_response):
        """Test GraphQL query with authentication token."""
        with patch.object(SESSION, "post") as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_graphql_response
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            query = "query { getAllGyms { id } }"
            _run_graphql(query, token="test-token")
            
            # Verify Authorization header was set
            call_kwargs = mock_post.call_args.kwargs
            assert call_kwargs is not None
            assert "headers" in call_kwargs, f"headers not in kwargs: {list(call_kwargs.keys())}"
            headers = call_kwargs["headers"]
            assert "Authorization" in headers, f"Authorization not in headers: {list(headers.keys())}"
            assert headers["Authorization"] == "Bearer test-token"

    @pytest.mark.unit
    def test_graphql_error_response(self, mock_graphql_error_response):
        """Test handling of GraphQL error responses."""
        with patch.object(SESSION, "post") as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_graphql_error_response
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            query = "query { getAllGyms { id } }"
            
            with pytest.raises(RuntimeError) as exc_info:
                _run_graphql(query)
            
            assert "GraphQL error" in str(exc_info.value)
            assert "Unauthorized" in str(exc_info.value)

    @pytest.mark.unit
    def test_http_error(self):
        """Test handling of HTTP errors."""
        with patch.object(SESSION, "post") as mock_post:
            mock_response = Mock()
            mock_response.status_code = 500
            mock_response.raise_for_status.side_effect = requests.HTTPError("Server Error")
            mock_post.return_value = mock_response
            
            query = "query { getAllGyms { id } }"
            
            with pytest.raises(requests.HTTPError):
                _run_graphql(query)

    @pytest.mark.unit
    def test_non_json_response(self):
        """Test handling of non-JSON responses."""
        with patch.object(SESSION, "post") as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.side_effect = ValueError("Not JSON")
            mock_response.text = "HTML response here..."
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            query = "query { getAllGyms { id } }"
            
            with pytest.raises(RuntimeError) as exc_info:
                _run_graphql(query)
            
            assert "Non-JSON response" in str(exc_info.value)

    @pytest.mark.unit
    def test_empty_data_response(self):
        """Test handling of empty data response."""
        with patch.object(SESSION, "post") as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"data": {}}
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            query = "query { getAllGyms { id } }"
            result = _run_graphql(query)
            
            assert result == {}
