import streamlit as st
from utils.notion_client import get_notion_client
from notion_client import APIResponseError

st.title("⚙️ Settings")

# --- Connection status ---
st.subheader("🔌 Notion Connection")

try:
    notion = get_notion_client()
    # Use search as a lightweight connectivity check
    # since users.me() may not be available in notion-client
    notion.search(query="", page_size=1)
    st.success("✅ Connected to Notion successfully.")

except APIResponseError as e:
    st.error(f"❌ Notion API error: {e}")
    st.markdown("Check that `NOTION_TOKEN` is set correctly in `.streamlit/secrets.toml`.")
    st.stop()

except Exception as e:
    st.error(f"❌ Unexpected error: {e}")
    st.stop()

# --- Token info ---
st.subheader("🔑 Token")
st.markdown(
    "Your token is loaded from `.streamlit/secrets.toml` and is never displayed here. "
    "To rotate your token, update the file and restart the app."
)

with st.expander("How to set up secrets.toml"):
    st.code(
        """
# .streamlit/secrets.toml
NOTION_TOKEN = "secret_xxxxxxxxxxxx"
        """,
        language="toml",
    )

# --- Cache management ---
st.subheader("🗄️ Cache")
st.markdown(
    "Database lists and schemas are cached to speed up the app. "
    "Clear the cache if you've recently added databases or changed property schemas in Notion."
)

if st.button("🔄 Clear Cache"):
    st.cache_data.clear()
    st.cache_resource.clear()
    st.success("✅ Cache cleared. Data will be re-fetched on next use.")