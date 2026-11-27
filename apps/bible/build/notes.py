"""Reads the footnote and cross-reference pages: {key: content}, the key being
the fragment the text's mark links to (f01001006.1, c01001001.a)."""
from __future__ import annotations

import re
from html import escape
from html.parser import HTMLParser
from typing import Dict, List, Optional

from .text import SPACE, VID


class FootnoteParser(HTMLParser):
    """h4 id=fKEY, then p.note: '[n]' link, the verse it is on, the note. Kept as
    escaped HTML with <i> for the ePub's emphasis and small capitals."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.notes: Dict[str, str] = {}
        self.key: Optional[str] = None
        self.out: List[str] = []
        self.in_note = False
        self.skip = 0          # inside the '[n]' link or the 'chapter:verse' label
        self.links = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h4":
            self.key = a.get("id") or None
        elif tag == "p" and "note" in (a.get("class") or "").split():
            self.in_note, self.out, self.links = True, [], 0
        elif not self.in_note:
            return
        elif tag == "a":
            self.links += 1
            if self.links == 1:
                self.skip += 1
        elif tag == "span" and a.get("class") == "footnote-ref":
            self.skip += 1
        elif tag == "em":
            self.out.append("<i>")
        elif tag == "span" and (a.get("class") or "").startswith("smallcap"):
            self.out.append('<span class="sc">')
        elif tag == "span":
            self.out.append("<span>")

    def handle_endtag(self, tag):
        if not self.in_note:
            return
        if tag == "p":
            if self.key:
                self.notes[self.key] = SPACE.sub(" ", "".join(self.out)).strip()
            self.in_note, self.key = False, None
        elif tag == "a" and self.skip and self.links == 1:
            self.skip -= 1
        elif tag == "span" and self.skip:
            self.skip -= 1
        elif tag == "em":
            self.out.append("</i>")
        elif tag == "span":
            self.out.append("</span>")

    def handle_data(self, data):
        if self.in_note and not self.skip:
            self.out.append(escape(data, quote=False))


class CrossrefParser(HTMLParser):
    """p.crossref: the verse label, then per letter (a id=cKEY) its references:
    links to vBBCCCVVV with their label ([label, "JOB.38.4"]), and the commas
    and semicolons between them (plain strings)."""

    def __init__(self, codes: List[str]):
        super().__init__(convert_charrefs=True)
        self.codes = codes
        self.refs: Dict[str, list] = {}
        self.parts: Optional[list] = None      # the references of the letter being read
        self.in_p = False
        self.skip = 0                          # inside the verse label or the letter
        self.link: Optional[str] = None        # the open reference link's target, while its label is read
        self.label = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag == "p" and cls == "crossref":
            self.in_p, self.parts = True, None
        elif not self.in_p:
            return
        elif tag == "span" and cls in ("crossref-verse", "crossref-letter"):
            self.skip += 1
        elif tag == "a" and a.get("id"):
            self.parts = self.refs.setdefault(a["id"], [])
        elif tag == "a" and self.parts is not None and not self.skip:
            href = a.get("href") or ""
            m = VID.match(href.split("#", 1)[1] if "#" in href else "")
            self.link, self.label = "", ""
            if m and 1 <= int(m.group(1)) <= len(self.codes):
                self.link = "%s.%d.%d" % (self.codes[int(m.group(1)) - 1], int(m.group(2)), int(m.group(3)))

    def handle_endtag(self, tag):
        if not self.in_p:
            return
        if tag == "p":
            self.in_p, self.parts, self.link = False, None, None
        elif tag == "span" and self.skip:
            self.skip -= 1
        elif tag == "a" and self.link is not None:
            label = SPACE.sub(" ", self.label).strip()
            if label and self.parts is not None:
                self.parts.append([label, self.link])
            self.link = None

    def handle_data(self, data):
        if not self.in_p or self.skip or self.parts is None:
            return
        if self.link is not None:
            self.label += data
            return
        text = SPACE.sub(" ", data)
        if text.strip():
            self.parts.append(text)


def footnotes(pages: List[str]) -> Dict[str, str]:
    parser = FootnoteParser()
    for page in pages:
        parser.feed(page)
    parser.close()
    return parser.notes


def crossrefs(pages: List[str], codes: List[str]) -> Dict[str, list]:
    parser = CrossrefParser(codes)
    for page in pages:
        parser.feed(page)
    parser.close()
    return parser.refs

