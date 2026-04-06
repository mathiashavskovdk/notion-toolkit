import streamlit as st
from utils.notion_client import get_notion_client

st.set_page_config(
    page_title="Notion Toolkit",
    page_icon="🛠️",
    layout="wide"
)

# Validate connection on startup
try:
    get_notion_client()
except Exception as e:
    st.error(f"Failed to connect to Notion: {e}")
    st.stop()

# --- Pages ---
bulk_create = st.Page(
    "pages/bulk_create.py",
    title="Bulk Create Pages",
    icon="📝",
)

# --- Future tools (uncomment as you build them) ---
# page_browser = st.Page(
#     "pages/page_browser.py",
#     title="Page Browser",
#     icon="🔍",
# )
# database_explorer = st.Page(
#     "pages/database_explorer.py",
#     title="Database Explorer",
#     icon="🗄️",
# )

settings = st.Page(
    "pages/settings.py",
    title="Settings",
    icon="⚙️",
)

# --- Navigation ---
pg = st.navigation(
    {
        "Tools": [bulk_create],
        # "Tools": [bulk_create, page_browser, database_explorer],
        "Config": [settings],
    }
)

pg.run()