import streamlit as st
from notion_client import Client, APIResponseError

@st.cache_resource
def get_notion_client() -> Client:
    """
    Initialise and validate an authenticated Notion API client.

    Reads the integration token from Streamlit secrets, constructs a
    ``notion_client.Client``, and immediately validates the token with a
    lightweight ``users.me()`` call. The resulting client is cached as a
    shared resource by Streamlit, so only one instance is created per app
    session across all threads.

    Returns:
        An authenticated ``notion_client.Client`` instance ready for use.

    Raises:
        KeyError: If ``NOTION_TOKEN`` is absent from Streamlit secrets.
        ConnectionError: If the token is invalid or the Notion API is
            unreachable, wrapping the underlying ``APIResponseError``.

    Example:
        >>> notion = get_notion_client()
        >>> notion.databases.retrieve("abc-123")
    """
    token = st.secrets["NOTION_TOKEN"]
    client = Client(auth=token)
    try:
        client.users.me()
    except APIResponseError as e:
        raise ConnectionError(f"Notion API error: {e}")
    return client