"""Errors shown on the pill are short and clear."""
import requests

from utter.app import friendly_error
from utter.transcriber import GroqHTTPError


def _http_error(status):
    r = requests.Response()
    r.status_code = status
    return requests.HTTPError(response=r)


def test_wrong_key_from_speech_engine():
    assert friendly_error(GroqHTTPError(401, "invalid api key")) == "Groq key is wrong - check Settings"


def test_wrong_key_from_ai_cleanup():
    assert friendly_error(_http_error(401)) == "Groq key is wrong - check Settings"


def test_rate_limit():
    assert friendly_error(GroqHTTPError(429)) == "Groq limit reached - try again soon"


def test_other_errors_are_shortened():
    msg = friendly_error(RuntimeError("x" * 300))
    assert len(msg) == 80
