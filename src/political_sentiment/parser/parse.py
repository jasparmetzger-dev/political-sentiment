import logging
import datetime

from political_sentiment.parser.models import *

logger = logging.getLogger(__name__)

def parse_document(doc) -> Speech:

    speech: Speech

    validate_speech(speech)
    return speech
