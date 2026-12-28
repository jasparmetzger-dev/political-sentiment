from political_sentiment.config import settings
from political_sentiment.ingestion.query import _ping_endpoint, fetch_all, show_schema

settings.configure_logging()

print(settings.ROOT_DIR.parents[1])
