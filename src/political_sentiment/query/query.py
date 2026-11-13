import requests
import logging

from political_sentiment.config import settings

logger = logging.getLogger(__name__)


def ping_endpoint(url = settings.BASE_ENDPOINT + "/vorgang"):
    logger.info("Testing [GET] on [%s]", url)
    response = requests.get(url=url, params={"apikey": settings.API_KEY})
    logger.info("Endpooint returned %s", response)
