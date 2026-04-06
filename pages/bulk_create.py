import streamlit as st
import time
from notion_client import APIResponseError
from utils.notion_client import get_notion_client
from utils.notion_helpers import get_databases, get_db_properties
from utils.text_utils import clean_text, is_number, parse_lines
from config import (
    NOTION_API_DELAY,
    NOTION_RETRY_LIMIT,
    NOTION_RETRY_BACKOFF,
    DEFAULT_TEXTAREA_HEIGHT,
    CLEANED_TEXTAREA_HEIGHT,
)

st.title("📝 Bulk Create Pages")

# --- Database selection ---
# Fetch all Notion databases accessible to the integration
databases = get_databases()
if not databases:
    st.warning("No databases found. Check your Notion integration has access to at least one database.")
    st.stop()

# Build a name -> ID mapping for the selectbox
db_options = {d["name"]: d["id"] for d in databases}
db_choice = st.selectbox("📂 Select Notion Database", options=["-- Select a database --"] + list(db_options.keys()))
if db_choice == "-- Select a database --":
    st.stop()

# Resolve the selected database ID and fetch its schema and select-type properties
database_id = db_options[db_choice]
db_schema, select_properties = get_db_properties(database_id)

# --- Text input & cleaning ---
# Accept raw multiline text from the user, then clean and normalize it
raw_text = st.text_area("✏️ Paste your multiline text here:", height=DEFAULT_TEXTAREA_HEIGHT)
cleaned_text = clean_text(raw_text)

# Show a collapsible preview of the cleaned text and line count
with st.expander("🧾 Cleaned Output", expanded=False):
    st.text_area("Cleaned text", value=cleaned_text, height=CLEANED_TEXTAREA_HEIGHT, disabled=True)
    st.markdown(f"**Identified lines:** {len([ln for ln in cleaned_text.splitlines() if ln.strip()])}")

if not cleaned_text.strip():
    st.info("✏️ Paste text above to see property mappings.")
    st.stop()

# Split cleaned text into non-empty lines and parse each into title + parenthesis groups
lines = [ln for ln in cleaned_text.splitlines() if ln.strip()]
parsed_lines = parse_lines(lines)

# --- Property mapper ---
st.subheader("🔗 Property Mapper")

# Determine the maximum number of parenthesis groups found across all parsed lines
max_paren_count = max((len(item["groups"]) for item in parsed_lines), default=0)
select_type_used = False  # Tracks whether any group is mapped to a select/multi_select property

if max_paren_count == 0:
    # No parenthesis groups detected; only the page title (Name) will be populated
    st.info("No mappable parentheses detected. Only 'Name' will be used.")
    paren_mapping = {}
else:
    st.markdown(f"Detected up to **{max_paren_count}** parenthesis groups. Map each to a Notion property below.")

    # Collect all values for each group index across all lines
    paren_groups: dict[int, list[str]] = {i: [] for i in range(max_paren_count)}
    for item in parsed_lines:
        for i, group_text in enumerate(item["groups"]):
            if group_text:
                paren_groups[i].append(group_text)

    # Infer whether each group contains numeric or text values
    group_type: dict[int, str] = {}
    for i, vals in paren_groups.items():
        non_empty = [v for v in vals if v]
        group_type[i] = "number" if non_empty and all(is_number(v) for v in non_empty) else "text"

    # Use the line with the most groups as the example for UI hints
    example_item = next((item for item in parsed_lines if len(item["groups"]) == max_paren_count), None)
    examples = example_item["groups"] if example_item else []

    paren_mapping: dict[int, str] = {}
    select_like_types = ["select", "multi_select"]

    # Render a selectbox for each parenthesis group so the user can map it to a Notion property
    for i in range(max_paren_count):
        dtype = group_type[i]
        example_text = f"— example: `{examples[i].strip()}`" if i < len(examples) else ""

        # Filter compatible Notion property types based on the detected data type
        valid_types = (
            ["number", "rich_text", "phone_number", "select", "multi_select"]
            if dtype == "number"
            else ["rich_text", "url", "email", "phone_number", "select", "multi_select"]
        )
        # Only show database properties whose type is compatible; exclude the title field "Name"
        valid_props = [name for name, meta in db_schema.items() if meta["type"] in valid_types and name != "Name"]
        options = ["None"] + valid_props if valid_props else ["None"]

        selected_prop = st.selectbox(
            f"Group {i + 1} ({dtype.upper()}) {example_text}",
            options=options,
            key=f"paren_prop_{i}"
        )
        paren_mapping[i] = selected_prop

        # Warn the user if any mapping targets a select/multi_select property
        if selected_prop != "None" and db_schema[selected_prop]["type"] in select_like_types:
            select_type_used = True

if select_type_used:
    st.warning("⚠️ Mapping to a `select` or `multi_select` property may create many new options. Use with caution.")

# --- Select defaults ---
# Allow the user to set a default value for any select/multi_select property not already mapped
if select_properties:
    st.markdown("### 🎛 Default Values for Select Properties")
    mapped_props = {v for v in paren_mapping.values() if v != "None"}
    select_defaults = {
        prop: st.selectbox(prop, options=["None"] + opts, key=f"default_{prop}")
        for prop, opts in select_properties.items()
        if prop not in mapped_props  # Skip properties already handled by the group mapper
    }
else:
    select_defaults = {}

# --- Create pages ---
if st.button("🚀 Create Notion Pages"):
    notion = get_notion_client()
    progress = st.progress(0)
    progress_text = st.empty()
    total = len(parsed_lines)
    created_count = 0
    start_time = time.time()

    for idx, item in enumerate(parsed_lines):
        # Skip any blank lines that slipped through
        if not item["original"].strip():
            continue

        title_text = item["title"]
        matches = item["groups"]

        # Start the properties payload with the required page title
        props = {"Name": {"title": [{"text": {"content": title_text}}]}}

        # Map each parenthesis group to its target Notion property, formatted by type
        for i, content in enumerate(matches):
            if i in paren_mapping and paren_mapping[i] != "None":
                prop_name = paren_mapping[i]
                prop_type = db_schema[prop_name]["type"]

                if prop_type == "number":
                    try:
                        # Strip commas from numbers (e.g. "1,000" -> 1000.0)
                        props[prop_name] = {"number": float(content.replace(",", ""))}
                    except ValueError:
                        props[prop_name] = {"number": None}
                elif prop_type == "url":
                    props[prop_name] = {"url": content}
                elif prop_type == "email":
                    props[prop_name] = {"email": content}
                elif prop_type == "phone_number":
                    props[prop_name] = {"phone_number": content}
                elif prop_type == "select":
                    props[prop_name] = {"select": {"name": content}}
                elif prop_type == "multi_select":
                    props[prop_name] = {"multi_select": [{"name": content}]}
                else:
                    # Fall back to rich_text for any other compatible property type
                    props[prop_name] = {"rich_text": [{"text": {"content": content}}]}

        # Apply any user-defined default values for unmapped select properties
        for prop, val in select_defaults.items():
            if val != "None" and prop not in props:
                p_type = db_schema[prop]["type"]
                if p_type == "select":
                    props[prop] = {"select": {"name": val}}
                elif p_type == "multi_select":
                    props[prop] = {"multi_select": [{"name": val}]}

        # Attempt to create the Notion page, retrying up to NOTION_RETRY_LIMIT times on API errors
        retry_count = 0
        while True:
            try:
                notion.pages.create(parent={"data_source_id": database_id}, properties=props)
                created_count += 1
                break
            except APIResponseError as e:
                retry_count += 1
                if retry_count > NOTION_RETRY_LIMIT:
                    st.error(f"❌ Failed to create '{title_text}': {e}")
                    break
                time.sleep(NOTION_RETRY_BACKOFF * retry_count)  # Exponential-ish back-off before retrying

        # Throttle requests to stay within Notion's rate limit (~3 req/s)
        time.sleep(NOTION_API_DELAY)

        # Update the progress bar and counter
        progress.progress((idx + 1) / total)
        progress_text.text(f"{idx + 1} / {total}")

    # Clear the progress counter and show a summary
    progress_text.empty()
    elapsed = time.time() - start_time
    mins, secs = divmod(int(elapsed), 60)
    st.success(f"✅ Created {created_count} of {total} pages in {f'{mins}m {secs}s' if mins else f'{secs}s'}!")