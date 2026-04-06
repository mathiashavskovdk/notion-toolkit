import streamlit as st
from utils.notion_client import get_notion_client

@st.cache_data(show_spinner=False)
def get_databases() -> list[dict]:
    """
    Fetch all active Notion databases accessible to the integration.

    Queries the Notion API for objects of type ``data_source``, then filters
    out any archived entries. Results are cached by Streamlit so the API is
    only called once per session.

    Returns:
        A list of dicts, one per active database, each containing:
            - **name** (str): The plain-text title of the database.
            - **id** (str): The Notion database ID.

    Raises:
        notion_client.APIResponseError: If the Notion API request fails.

    Example:
        >>> get_databases()
        [{"name": "Projects", "id": "abc-123"}, {"name": "Tasks", "id": "def-456"}]
    """
    notion = get_notion_client()
    results = notion.search(filter={"property": "object", "value": "data_source"})
    return [
        {"name": d["title"][0]["plain_text"], "id": d["id"]}
        for d in results["results"]
        if d["object"] == "data_source" and not d.get("archived")
    ]

@st.cache_data(show_spinner=False)
def get_db_properties(db_id: str) -> tuple[dict, dict]:
    """
    Retrieve the property schema for a Notion database.

    Fetches the full property map for the given database and additionally
    builds a filtered view containing only ``select`` and ``multi_select``
    properties, with their available option names pre-extracted. Results are
    cached by Streamlit so repeated calls with the same ``db_id`` do not
    trigger additional API requests.

    Args:
        db_id: The Notion database ID whose schema should be retrieved.

    Returns:
        A two-element tuple of:
            - **props** (dict): The complete property schema as returned by
              the Notion API, keyed by property name.
            - **select_props** (dict): A filtered subset containing only
              ``select`` and ``multi_select`` properties, mapping each
              property name to a list of its option name strings.

    Raises:
        notion_client.APIResponseError: If the Notion API request fails or
            ``db_id`` does not correspond to an existing database.

    Example:
        >>> props, select_props = get_db_properties("abc-123")
        >>> select_props
        {"Status": ["To Do", "In Progress", "Done"], "Priority": ["Low", "High"]}
    """
    notion = get_notion_client()
    db = notion.data_sources.retrieve(db_id)
    props = db["properties"]

    select_props = {}
    for name, p in props.items():
        if p["type"] in ["select", "multi_select"]:
            select_props[name] = [opt["name"] for opt in p[p["type"]]["options"]]

    return props, select_props