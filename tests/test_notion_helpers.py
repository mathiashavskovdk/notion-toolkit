"""Tests for utils/notion_helpers.py."""
import pytest
from unittest.mock import MagicMock, patch


def _make_db(db_id: str, name: str, archived: bool = False) -> dict:
    """Build a minimal Notion database object."""
    return {
        "object": "data_source",
        "id": db_id,
        "archived": archived,
        "title": [{"plain_text": name}],
    }


def _make_search_response(*dbs: dict) -> dict:
    return {"results": list(dbs)}


# ---------------------------------------------------------------------------
# get_databases
# ---------------------------------------------------------------------------

class TestGetDatabases:
    def _call(self, notion_mock):
        with patch("utils.notion_helpers.get_notion_client", return_value=notion_mock):
            from utils.notion_helpers import get_databases
            return get_databases()

    def test_returns_name_and_id(self):
        notion = MagicMock()
        notion.search.return_value = _make_search_response(
            _make_db("abc-1", "Projects"),
            _make_db("abc-2", "Tasks"),
        )
        result = self._call(notion)
        assert result == [
            {"name": "Projects", "id": "abc-1"},
            {"name": "Tasks", "id": "abc-2"},
        ]

    def test_filters_out_archived(self):
        notion = MagicMock()
        notion.search.return_value = _make_search_response(
            _make_db("abc-1", "Active"),
            _make_db("abc-2", "Archived", archived=True),
        )
        result = self._call(notion)
        assert len(result) == 1
        assert result[0]["name"] == "Active"

    def test_filters_non_data_source_objects(self):
        notion = MagicMock()
        page_obj = {
            "object": "page",
            "id": "page-1",
            "archived": False,
            "title": [{"plain_text": "A Page"}],
        }
        notion.search.return_value = _make_search_response(
            _make_db("db-1", "Real DB"),
            page_obj,
        )
        result = self._call(notion)
        assert len(result) == 1
        assert result[0]["id"] == "db-1"

    def test_empty_results(self):
        notion = MagicMock()
        notion.search.return_value = {"results": []}
        result = self._call(notion)
        assert result == []

    def test_calls_search_with_correct_filter(self):
        notion = MagicMock()
        notion.search.return_value = {"results": []}
        self._call(notion)
        notion.search.assert_called_once_with(
            filter={"property": "object", "value": "data_source"}
        )


# ---------------------------------------------------------------------------
# get_db_properties
# ---------------------------------------------------------------------------

class TestGetDbProperties:
    def _call(self, notion_mock, db_id="db-123"):
        with patch("utils.notion_helpers.get_notion_client", return_value=notion_mock):
            from utils.notion_helpers import get_db_properties
            return get_db_properties(db_id)

    def _make_notion_with_props(self, properties: dict) -> MagicMock:
        notion = MagicMock()
        notion.data_sources.retrieve.return_value = {"properties": properties}
        return notion

    def test_returns_full_props(self):
        props = {
            "Name": {"type": "title", "title": {}},
            "Notes": {"type": "rich_text", "rich_text": {}},
        }
        notion = self._make_notion_with_props(props)
        returned_props, _ = self._call(notion)
        assert returned_props is props

    def test_select_props_extracted(self):
        props = {
            "Status": {
                "type": "select",
                "select": {"options": [{"name": "To Do"}, {"name": "Done"}]},
            },
        }
        notion = self._make_notion_with_props(props)
        _, select_props = self._call(notion)
        assert select_props == {"Status": ["To Do", "Done"]}

    def test_multi_select_props_extracted(self):
        props = {
            "Tags": {
                "type": "multi_select",
                "multi_select": {"options": [{"name": "A"}, {"name": "B"}]},
            },
        }
        notion = self._make_notion_with_props(props)
        _, select_props = self._call(notion)
        assert select_props == {"Tags": ["A", "B"]}

    def test_non_select_types_excluded_from_select_props(self):
        props = {
            "Name": {"type": "title", "title": {}},
            "Count": {"type": "number", "number": {}},
            "Status": {
                "type": "select",
                "select": {"options": [{"name": "Active"}]},
            },
        }
        notion = self._make_notion_with_props(props)
        _, select_props = self._call(notion)
        assert set(select_props.keys()) == {"Status"}

    def test_empty_options_list(self):
        props = {
            "Priority": {
                "type": "select",
                "select": {"options": []},
            },
        }
        notion = self._make_notion_with_props(props)
        _, select_props = self._call(notion)
        assert select_props == {"Priority": []}

    def test_calls_retrieve_with_correct_db_id(self):
        notion = self._make_notion_with_props({})
        self._call(notion, db_id="my-db-id")
        notion.data_sources.retrieve.assert_called_once_with("my-db-id")

    def test_mixed_select_and_multi_select(self):
        props = {
            "Status": {
                "type": "select",
                "select": {"options": [{"name": "Open"}, {"name": "Closed"}]},
            },
            "Tags": {
                "type": "multi_select",
                "multi_select": {"options": [{"name": "X"}]},
            },
        }
        notion = self._make_notion_with_props(props)
        _, select_props = self._call(notion)
        assert select_props["Status"] == ["Open", "Closed"]
        assert select_props["Tags"] == ["X"]
