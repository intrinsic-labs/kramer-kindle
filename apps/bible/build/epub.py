"""Which files of the ePub hold which book. The Crossway ePub names its pages
bNN.MM.<Book>.<kind>.html, NN the book (01-66), MM a part of a long book, kind
one of text, footnotes, crossrefs, main. Read from the zip, never unpacked."""
from __future__ import annotations

import re
import zipfile
from typing import Dict, List

NAME = re.compile(r"(?:^|/)b(\d\d)\.(\d\d)\.[^/]*\.(text|footnotes|crossrefs)\.x?html$")
MOST = 8 * 1024 * 1024        # no one page of a Bible is this big; a larger one is not read


class EpubError(Exception):
    pass


class Epub:
    def __init__(self, path: str):
        try:
            self.zip = zipfile.ZipFile(path)
        except (OSError, zipfile.BadZipFile) as err:
            raise EpubError("not an ePub: %s" % err)
        # {book number: {kind: [names in order]}}
        self.parts: Dict[int, Dict[str, List[str]]] = {}
        for name in sorted(self.zip.namelist()):
            m = NAME.search(name)
            if m:
                self.parts.setdefault(int(m.group(1)), {}).setdefault(m.group(3), []).append(name)

    def books(self) -> List[int]:
        return sorted(n for n in self.parts if self.parts[n].get("text"))

    def pages(self, book: int, kind: str) -> List[str]:
        """The decoded pages of one kind for a book, in order."""
        out = []
        for name in self.parts.get(book, {}).get(kind, []):
            info = self.zip.getinfo(name)
            if info.file_size > MOST:
                raise EpubError("%s is too big to be a page" % name)
            out.append(self.zip.read(name).decode("utf-8", "replace"))
        return out
