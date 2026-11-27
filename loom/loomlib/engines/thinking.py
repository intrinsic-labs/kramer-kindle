"""How much a chat model is asked to think before it writes. A loom wants a
few words at once, so thinking is switched off wherever the model allows.
Some models cannot write without it (OpenRouter's list says which, as
`reasoning.mandatory`): those are asked for the least they offer, and given
room for it on top of the words asked for, since thinking is paid for out
of the same allowance. The thinking itself is never sent back."""
from __future__ import annotations

import re
from typing import Optional, Tuple

LADDER = ("minimal", "low", "medium", "high", "xhigh", "max")
ROOM = 2000            # tokens allowed for thinking, beyond the words asked for
ROOMS = {"medium": 4000, "high": 8000, "xhigh": 12000, "max": 16000}      # more, for the efforts that think more
LEAST = "least"        # the setting that means: off where it may be, else the least on offer
ABOUT = re.compile(r"reasoning|thinking", re.I)


def slim(listed) -> Optional[dict]:
    """What OpenRouter's entry says of a model's thinking, cut down: must it, and the efforts it offers."""
    if not isinstance(listed, dict):
        return None
    return {"must": bool(listed.get("mandatory")),
            "efforts": [e for e in listed.get("supported_efforts") or [] if isinstance(e, str)]}


def least(efforts) -> str:
    return next((e for e in LADDER if e in (efforts or [])), "")


def choices(known: Optional[dict], takes: bool) -> list:
    """What the settings screen offers for this model, least first; one entry or none means nothing to choose."""
    if not takes and not known:
        return []
    known = known or {}
    efforts = known.get("efforts") or ["low", "medium", "high"]
    same = least(efforts) if known.get("must") or (known.get("efforts") and "none" not in efforts) else ""
    return [LEAST] + [e for e in LADDER if e in efforts and e != same]      # `same`: what least already comes to


def request(known: Optional[dict], takes: bool, must: bool = False, wanted: str = LEAST) -> Tuple[Optional[dict], int]:
    """(the `reasoning` to send, or None for none; the room to add to max_tokens for it).
    known: the model's slimmed entry, if the list has one. takes: it lists `reasoning` as a setting.
    must: it has already refused to have thinking switched off. wanted: the effort chosen in settings."""
    known = known or {}
    efforts = known.get("efforts") or []
    if wanted in LADDER and (takes or known) and (not efforts or wanted in efforts):
        return {"effort": wanted, "exclude": True}, ROOMS.get(wanted, ROOM)
    if not (must or known.get("must")):
        if not takes:
            return None, 0
        if not efforts or "none" in efforts:
            return {"effort": "none", "exclude": True}, 0
    effort = least(efforts)
    return (dict({"exclude": True}, effort=effort) if effort else {"exclude": True}), ROOM


def refused(err) -> bool:
    """A 400 that is about thinking: the model will not have it switched off, or not at that effort."""
    return getattr(err, "code", None) in (400, 422) and bool(ABOUT.search(str(err)))


def length(tokens: int) -> str:
    """Said to a model given room to think: the allowance no longer stops it at the length asked for."""
    return " Write about %d words and stop there, even mid-sentence." % max(3, round(tokens * 0.75))


def trimmed(text: str, tokens: int) -> str:
    """The same, enforced: cut at a word's end near the length asked for, should it run on."""
    most = tokens * 5
    if len(text) <= most:
        return text
    cut = text[:most]
    return cut[:cut.rfind(" ")] if " " in cut[most // 2:] else cut
