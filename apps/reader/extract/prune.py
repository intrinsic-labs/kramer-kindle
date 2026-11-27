"""Drops what is not the article: navigation, footers, forms, share bars,
comment sections, hidden things. By tag, by role, and by the words in a
class or id. A wrapper that holds most of the page's text is never dropped."""
from __future__ import annotations

import re

from .tree import Node, measure

TAGS = frozenset("nav footer aside menu figure".split())
ROLES = frozenset("navigation banner complementary contentinfo search dialog alert".split())
WORDS = frozenset("""nav navbar navigation menu sidebar footer comments comment respond share sharing social
  sharebar shares follow related recommended recirculation promo promoted newsletter subscribe subscription signup
  cookie cookies consent banner advert advertisement ads ad sponsor sponsored breadcrumb breadcrumbs toolbar popup
  modal paywall skip print hidden noprint navbox infobox sidebar reflist references reference editsection
  hatnote extra bookmarks labs labstabs prevnext endorsers redirectedfrom catlinks metadata toc thumb""".split())


def _words(node: Node) -> set:
    found: set = set()
    for name in ("class", "id"):
        found.update(w for w in re.split(r"[\s_]+", node.attrs.get(name, "").lower()) if w)
    return found | {w for part in list(found) for w in part.split("-")}


def _hidden(node: Node) -> bool:
    a = node.attrs
    return ("hidden" in a or a.get("aria-hidden") == "true"
            or re.search(r"display\s*:\s*none|visibility\s*:\s*hidden", a.get("style", ""), re.I) is not None)


def _drop(node: Node, total: int) -> bool:
    big = node.tlen > total * 0.5          # a wrapper around the whole article is not boilerplate
    if node.tag in ("html", "body", "main", "article") or big:
        return False
    return (node.tag in TAGS or node.tag == "form" or node.attrs.get("role", "") in ROLES
            or _hidden(node) or bool(_words(node) & WORDS))


def _walk(node: Node, total: int) -> None:
    kept = []
    for kid in node.kids:
        if isinstance(kid, str) or not _drop(kid, total):
            kept.append(kid)
            if not isinstance(kid, str):
                _walk(kid, total)
    node.kids = kept


def prune(root: Node) -> None:
    measure(root)
    _walk(root, root.tlen)
    measure(root)
