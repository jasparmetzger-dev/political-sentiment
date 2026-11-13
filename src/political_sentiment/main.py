from political_sentiment.config import settings
from political_sentiment.query.query import *

settings.configure_logging()


for doc in fetch_all():
    _ = doc
