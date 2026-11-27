"""A small made-up ePub shaped like the Crossway one (the real text is never
in this repository): every book and chapter of the canon, one verse each,
except for a few chapters written out to test headings, poetry, footnotes,
cross-references, a paragraph that runs over a chapter's start and a verse
number the text leaves out."""
from __future__ import annotations

import zipfile

from bible import canon

CR = '<span class="crossref"><small>&#160;</small><a id="cr{k}" href="x.crossrefs.html#c{k}">{l}</a></span>'
FN = '<span class="footnote">&#160;<a href="x.footnotes.html#f{k}" id="b{k}">[{n}]</a></span>'


def vid(book, c, v):
    return "%02d%03d%03d" % (book, c, v)


def chap(book, c):
    return '<span class="book-name"><a href="m.html">Book</a></span><span class="chapter-num"> %d </span>' % c


def verse(book, c, v):
    return '<span id="v%s" class="verse-num">%d</span>' % (vid(book, c, v), v)


GEN = "".join([
    '<p id="v01001001" class="heading">The Made <span class="smallcap">Up</span> Start</p>',
    '<p class="normal">', chap(1, 1), ' Alpha words ', CR.format(k="01001001.a", l="a"), 'beta.',
    ' ', verse(1, 1, 2), ' Gamma delta', FN.format(k="01001002.1", n=1), ' epsilon.', '</p>',
    '<p class="normal">', verse(1, 1, 3), ' Zeta eta theta.', ' ', chap(1, 2), ' Iota kappa.', '</p>',
    '<p class="heading">A Second Heading</p>',
    '<p class="normal">', verse(1, 2, 2), ' Lambda mu.', '</p>',
])
PSA1 = "".join([
    '<p class="psalm-title">A made up song.</p>',
    '<p class="line-group">', chap(19, 1), ' First line here,</p>',
    '<p class="line-indent">indented line <span class="selah">Selah</span></p>',
    '<p class="line">', verse(19, 1, 2), ' Second verse line.</p>',
])
MAT1 = '<p class="normal">%s One. %s Three.</p>' % (chap(40, 1), verse(40, 1, 3))
SPECIAL = {(1, 1): GEN, (1, 2): "", (19, 1): PSA1, (40, 1): MAT1}

FEET = ('<h4 class="new-page" id="f01001002.1">Footnote (<small><a href="t.html#b01001002.1">Back</a></small>)</h4>'
        '<p class="note"><a href="t.html#b01001002.1">[1]</a> <span class="footnote-ref">1:2</span> '
        'Or <em>made</em> <span class="smallcap">up</span></p>')
REFS = ('<p class="crossref"><span class="crossref-verse"><a href="t.html#v01001001">1:1</a></span> '
        '<span class="crossref-letter"><a id="c01001001.a" href="t.html#v01001001">a</a></span> '
        '<a href="t.html#v43003016">John 3:16</a>; <a href="t.html#v19001002">Ps. 1:2</a></p>')


def page(body):
    return '<?xml version="1.0" encoding="utf-8"?><html><body>%s</body></html>' % body


def book_text(n):
    out = []
    for c in range(1, canon.BOOKS[n - 1][3] + 1):
        if (n, c) in SPECIAL:
            out.append(SPECIAL[(n, c)])
        else:
            out.append('<p class="normal">%s Made up words.</p>' % chap(n, c))
    return page("".join(out))


def make(path, books=None):
    """Writes the ePub; `books` leaves the others out (to see the build refuse it)."""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        for n in books or range(1, 67):
            z.writestr("OEBPS/Text/b%02d.00.Book.text.html" % n, book_text(n))
            z.writestr("OEBPS/Text/b%02d.00.Book.footnotes.html" % n, page(FEET if n == 1 else ""))
            z.writestr("OEBPS/Text/b%02d.00.Book.crossrefs.html" % n, page(REFS if n == 1 else ""))
