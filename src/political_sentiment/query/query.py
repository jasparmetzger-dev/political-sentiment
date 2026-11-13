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
        params: dict[str, any] = PARAMS
    ):
    """
    Yields one page of document at a time
    """
    cursor = None
    logger.info("Starting the fetching process for %s", endpoint)

    doc_count = 0
    while True:
        if cursor: params["cursor"] = cursor

        response = requests.get(endpoint, params=params, timeout=60)
        response.raise_for_status()

        data = response.json()

        yield data["documents"]

        if data["cursor"] == cursor or data["documents"] is None:
            logger.info("Finished fetching...")
            break
        cursor = data["cursor"]

        doc_count += data["numFound"]
        logger.info("Successfully fetched %s documents, %s in total",
                    data["numFound"], doc_count)

    logger.info("Final amount of fetched data: %s. Success!", doc_count)



def ping_endpoint(url: str = settings.BASE_ENDPOINT + "/plenarprotokoll-text/901"):
    logger.info("Testing [GET] on [%s]", url)
    response = requests.get(url=url, params={"apikey": settings.API_KEY})
    logger.info("Endpooint returned %s", response)
    return response


def query_plenarprotokoll_text(start_date: str = "2026-01-01", end_date: str ="2026-11-01"):
    url = settings.BASE_ENDPOINT + "/plenarprotokoll-text"
    params={
        "apikey": settings.API_KEY,
        "f.datum.start": start_date,
        "f.datum.end": end_date
    }

    logger.info("Testing [GET] on [%s]", url)
    response = requests.get(url=url, params=params)
    logger.info("Endpoint returned %s", response)
    return response

def show_schema():
    from genson import SchemaBuilder
    b = SchemaBuilder()
    response = query_plenarprotokoll_text().json()
    b.add_object(response)
    schema = b.to_json(indent=2)
    return schema
