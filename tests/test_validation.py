import datetime
import logging

import pytest

from political_sentiment.config import settings
from political_sentiment.ingestion.models import (
    Metadata,
    Speaker,
    Speech,
    validate_speech,
)


def make_speech(**overrides):
    return Speech(**{
        "speaker": Speaker("A", "SPD"),
        "id": 1,
        "content": "Rede",
        "metadata": Metadata(is_party_in_opposition=True, sitzungs_id=241, BT_id=901),
        "date": datetime.date(settings.START_YEAR, 1, 1),
        **overrides,
    })


def test_valid_speech():
    speech = make_speech()
    assert validate_speech(speech)
    assert speech.offensiveness_score is None


@pytest.mark.parametrize("overrides, message", [
    ({"id": 0}, "invalid id"),
    ({"content": "  "}, "empty content"),
    ({"date": datetime.date(settings.START_YEAR - 1, 12, 31)}, "START_YEAR"),
    ({"speaker": Speaker(" ", "SPD")}, "Empty name"),
    ({"speaker": Speaker("A", "XYZ")}, "invalid party"),
    ({"metadata": Metadata(True, 0, 901)}, "Invalid external ids"),
    ({"metadata": Metadata(True, 241, 0)}, "Invalid external ids"),
])
def test_invalid_speech_is_rejected_and_logged(caplog, overrides, message):
    with caplog.at_level(logging.WARNING):
        assert not validate_speech(make_speech(**overrides))
    assert message in caplog.text
