# Notion API
NOTION_API_DELAY = 0.35       # seconds between page requests to avoid rate-limiting
NOTION_RETRY_LIMIT = 3        # max retries per page creation
NOTION_RETRY_BACKOFF = 2      # base multiplier for exponential backoff (seconds × retry count)

# UI
DEFAULT_TEXTAREA_HEIGHT = 400
CLEANED_TEXTAREA_HEIGHT = 250