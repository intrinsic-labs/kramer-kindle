"""What the page needs to draw itself, as plain data."""
from __future__ import annotations

from typing import List

from .. import models as model_choice
from .. import params, sysprompt
from ..session import Session

SHOWN_BEFORE = 1500  # characters of earlier story sent to the page


def _knob(knob: params.Knob, settings: dict, taken) -> dict:
    return {"key": knob.key, "label": knob.label, "shown": knob.shown(settings.get(knob.key, knob.default)),
            "hint": knob.hint, "used": not knob.sampler or taken is None or knob.key in taken}


def reader(session: Session, busy, status: str, version: int = 0, notice=None) -> dict:
    tree, node = session.tree, session.tree.current
    before = tree.text_before()
    settings = session.settings
    return {
        "v": version,
        "title": session.name,
        "depth": node.depth,
        "id": node.id,
        "engine": session.engine.name,
        "before": before[-SHOWN_BEFORE:],
        "clipped": len(before) > SHOWN_BEFORE,
        "text": node.text,
        "position": tree.position() + 1,
        "siblings": len(tree.siblings()),
        "children": len(node.children),
        "starred": node.starred,
        "is_root": node.parent is None,
        "branches": settings["branches"],
        "tokens": settings["tokens"],
        "busy": busy,
        "status": status,
        "notice": notice,
        "system": bool(settings["openrouter"].get("system_on")),
    }


def settings(session: Session) -> dict:
    """The settings screen: every knob with its value, whether the chosen model
    takes it, and how OpenRouter models are asked."""
    held = session.settings
    taken = model_choice.taken(held)
    remote = held["engine"] == "openrouter"
    if remote:
        from ..engines.openrouter import OpenRouterEngine
    return {"knobs": [_knob(k, held, taken) for k in params.KNOBS],
            "style": held["openrouter"].get("style", "auto") if remote else "",
            "way": OpenRouterEngine(held["openrouter"]["model"]).way() if remote else "",    # what auto comes to
            "effort": held["openrouter"].get("effort", "least"),
            "efforts": model_choice.efforts(held) if remote and OpenRouterEngine(
                held["openrouter"]["model"], style=held["openrouter"].get("style", "auto")).way() == "chat" else [],
            "model": session.engine.name}


def system(session: Session) -> dict:
    """The system prompt screen: the words kept, whether they are sent, and whether the chosen model would get them."""
    held = session.settings
    remote = held["engine"] == "openrouter"
    if remote:
        from ..engines.openrouter import OpenRouterEngine
    way = OpenRouterEngine(held["openrouter"]["model"], style=held["openrouter"].get("style", "auto")).way() if remote else ""
    reaches = "It is sent to %s." % session.engine.name if way == "chat" else \
        "%s is asked with raw text, which has no system prompt: set Ask it as to chat in Settings to use this." \
        % session.engine.name if remote else "The model on this Kindle takes raw text only, so this is for OpenRouter chat models."
    return {"on": bool(held["openrouter"].get("system_on")), "text": sysprompt.read(), "starter": sysprompt.STARTER,
            "limit": sysprompt.LIMIT, "reaches": reaches}


def tree_map(session: Session) -> List[dict]:
    tree = session.tree
    return [{
        "id": node.id,
        "depth": depth,
        "text": " ".join(node.text.split())[:90] or "(empty)",
        "children": len(node.children),
        "starred": node.starred,
        "current": node is tree.current,
    } for node, depth in tree.root.outline()]


def trees(session: Session, names: List[str]) -> List[dict]:
    return [{"label": name, "value": name, "current": name == session.name} for name in names]


def _row(m: dict, now: str, full: bool = False) -> dict:
    price = "free" if not m["out"] else "$%s/M" % ("%.2f" % m["out"]).rstrip("0").rstrip(".")
    size = "%dk" % round(m["ctx"] / 1000) if m["ctx"] else ""
    return {"label": m["id"] if full else m["id"].split("/", 1)[1], "value": m["id"], "current": m["id"] == now,
            "side": " · ".join(x for x in (size, price, "base" if m.get("base") else "raw" if m["open"] and m["raw"] else "") if x)}


def models(settings: dict, group: str = "") -> dict:
    """Rows for the model picker: the top level (the models on this device,
    recent choices, then groups to open), or one group's models."""
    now = model_choice.current(settings)
    if group == model_choice.BASE:
        return {"rows": [_row(m, now, True) for m in model_choice.base_models()], "note": ""}
    if group == model_choice.RAW:
        return {"rows": [_row(m, now, True) for m in model_choice.raw_models()], "note": ""}
    if group:
        return {"rows": [_row(m, now) for m in model_choice.by_provider(group)], "note": ""}
    rows = [{"label": m["name"], "value": m["path"], "current": m["current"], "side": m["side"]}
            for m in model_choice.on_device(settings)]
    if not model_choice.has_key(settings):
        return {"rows": rows, "note": "No OpenRouter key on this Kindle yet."}
    listed = {m["id"]: m for m in model_choice.catalog().models()}
    rows += [_row(listed[m], now, True) if m in listed else {"label": m, "value": m, "current": m == now, "side": ""}
             for m in model_choice.recent(settings)]
    raw = model_choice.raw_models()
    base = model_choice.base_models()
    if base:                # OpenRouter often lists none; an empty group would only be a dead end
        rows.append({"label": "Base models  (%d)" % len(base), "group": model_choice.BASE})
    rows.append({"label": "Raw text: open instruct models, no chat wrapper  (%d)" % len(raw), "group": model_choice.RAW})
    rows += [{"label": "%s  (%d)" % (name, count), "group": name} for name, count in model_choice.providers()]
    return {"rows": rows, "note": ""}
