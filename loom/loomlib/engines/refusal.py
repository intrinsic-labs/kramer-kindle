"""An HTTP refusal from OpenRouter as words: what the status means in plain
terms, and what OpenRouter (and the model's host behind it) said itself."""
from __future__ import annotations

import json

from . import EngineError

# status: (heading, what it means here)
MEANS = {
    400: ("Request refused", "OpenRouter did not accept the request as it was sent"),
    401: ("Key refused", "the OpenRouter key on this Kindle was not accepted"),
    402: ("Out of credit", "the OpenRouter account has no credit left for this"),
    403: ("Not allowed", "the model or its host turned the request away (often its content filter)"),
    404: ("Model not found", "OpenRouter has no host serving this model this way just now"),
    408: ("Timed out", "the model took too long to start answering"),
    413: ("Too much text", "the story sent is longer than this model takes"),
    422: ("Request refused", "the model does not take one of the settings sent"),
    429: ("Too many requests", "the model is rate-limited just now: wait a little, or pick another"),
    500: ("OpenRouter fault", "something failed at OpenRouter"),
    502: ("Model host fault", "the model's host is down or sent a bad answer"),
    503: ("No host available", "no host can serve this model just now"),
    504: ("Timed out", "the model's host did not answer in time"),
    529: ("Model host overloaded", "the model's host is overloaded just now"),
}


def _said(error: dict) -> str:
    """OpenRouter's message, with the host's own where it passes one on."""
    said = str(error.get("message") or "")
    inner = (error.get("metadata") or {}).get("raw")
    if isinstance(inner, str) and inner and inner not in said:
        try:
            inner = json.loads(inner).get("error", {}).get("message") or inner
        except (ValueError, AttributeError):
            pass
        said = "%s: %s" % (said, str(inner)[:300]) if said else str(inner)[:300]
    host = (error.get("metadata") or {}).get("provider_name")
    return "%s (host: %s)" % (said, host) if said and isinstance(host, str) and host else said


def refusal(status: int, error) -> EngineError:
    error = error if isinstance(error, dict) else {}
    code = error.get("code") if isinstance(error.get("code"), int) else status
    title, means = MEANS.get(code) or (("OpenRouter fault", "something failed on their side") if code >= 500
                                       else ("Request refused", "OpenRouter turned the request away"))
    said = _said(error)
    text = "%s.%s" % (means[0].upper() + means[1:], " It said: " + said if said else "")
    return EngineError(text, "%s (HTTP %d)" % (title, code), code)
