"""One kind of failure the owner should read as it is: a page that could not be
fetched or has no readable text. The message goes on screen unchanged."""
from __future__ import annotations


class ReadError(Exception):
    """transient: trying again later may work (the site or the network, not the page itself)."""

    def __init__(self, message: str = "", transient: bool = False):
        super().__init__(message)
        self.transient = transient
