"""Tests for utils/notion_client.py."""
import sys
import pytest
from unittest.mock import MagicMock, patch


# Retrieve the streamlit mock installed by conftest.py
_st_mock = sys.modules["streamlit"]


class TestGetNotionClient:
    def setup_method(self):
        """Reset the st.secrets mock before each test."""
        _st_mock.secrets = {"NOTION_TOKEN": "test-token-123"}

    def test_returns_client_on_valid_token(self):
        mock_client = MagicMock()
        mock_client.users.me.return_value = {"id": "user-1"}

        with patch("utils.notion_client.Client", return_value=mock_client) as MockClient:
            from utils.notion_client import get_notion_client
            result = get_notion_client()

        MockClient.assert_called_once_with(auth="test-token-123")
        mock_client.users.me.assert_called_once()
        assert result is mock_client

    def test_raises_key_error_when_token_missing(self):
        _st_mock.secrets = {}  # no NOTION_TOKEN key

        with patch("utils.notion_client.Client"):
            from utils.notion_client import get_notion_client
            with pytest.raises(KeyError):
                get_notion_client()

    def test_raises_connection_error_on_api_failure(self):
        class FakeAPIError(Exception):
            pass

        mock_client = MagicMock()
        mock_client.users.me.side_effect = FakeAPIError("Unauthorized")

        with patch("utils.notion_client.Client", return_value=mock_client):
            with patch("utils.notion_client.APIResponseError", FakeAPIError):
                from utils.notion_client import get_notion_client
                with pytest.raises(ConnectionError, match="Notion API error"):
                    get_notion_client()

    def test_uses_token_from_secrets(self):
        _st_mock.secrets = {"NOTION_TOKEN": "my-specific-token"}
        mock_client = MagicMock()

        with patch("utils.notion_client.Client", return_value=mock_client) as MockClient:
            from utils.notion_client import get_notion_client
            get_notion_client()

        MockClient.assert_called_once_with(auth="my-specific-token")
