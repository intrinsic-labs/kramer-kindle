"""A web address to an article ready for the page: fetch, check what came
back, extract. Used on the Kindle (reading a story) and on the Mac (saving)."""
from __future__ import annotations

from . import web
from .errors import ReadError
from .extract import extract


def read(url: str) -> dict:
    """{"url", "title", "site", "blocks"}; ReadError says why not, in a sentence."""
    page = web.fetch(url)
    if page.type == "application/pdf" or page.body[:5] == b"%PDF-":
        raise ReadError("This is a PDF. The reader can't open PDFs yet.")
    if page.type and page.type not in ("text/html", "application/xhtml+xml", "text/plain", "text/markdown", "text/x-markdown", "application/xml", "text/xml"):
        raise ReadError("This link is not a web page (it is %s)." % page.type)
    found = extract(page.body, page.url, page.charset, kind=page.type)
    return dict(found, url=url)
