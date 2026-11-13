from political_sentiment.config import settings
from political_sentiment.query.query import ping_endpoint

settings.configure_logging()

ping_endpoint()
