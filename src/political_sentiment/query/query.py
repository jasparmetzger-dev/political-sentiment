import requests

import logging

from political_sentiment.config import settings

logger = logging.getLogger(__name__)

PARAMS = {
    "f.datum.start": "1976-01-01",
    "f.zuordnung": "BT",
    "apikey": settings.API_KEY
}

def fetch_all(
        endpoint: str = settings.BASE_ENDPOINT + "/plenarprotokoll-text",
        params: dict[str, any] | None = None
    ):
    """
    Yields one page of document at a time
    """
    params = {**(params or PARAMS)}

    cursor = None
    doc_count = 0

    logger.info("Starting the fetching process for %s", endpoint)

    while True:
        if cursor: params["cursor"] = cursor

        response = requests.get(endpoint, params=params, timeout=60)
        response.raise_for_status()

        data = response.json()
        docs = data["documents"]
        yield docs # NOTE here is the return

        if data["cursor"] == cursor or docs == []:
            logger.info("Finished fetching...")
            break
        cursor = data["cursor"]

        doc_count += len(docs)
        if doc_count % 50 == 0:
            logger.info("Successfully fetched %s of the %s total documents",
                        doc_count, data["numFound"])

    logger.info("Final amount of fetched data: %s. Success!", doc_count)


def _ping_endpoint(url: str = settings.BASE_ENDPOINT + "/plenarprotokoll-text/901"):
    logger.info("Testing [GET] on [%s]", url)
    response = requests.get(url=url, params={"apikey": settings.API_KEY})
    logger.info("Endpooint returned %s", response)
    return response


def show_schema():
    from genson import SchemaBuilder
    b = SchemaBuilder()
    response = query_plenarprotokoll_text().json()
    b.add_object(response)
    schema = b.to_json(indent=2)
    return schema
