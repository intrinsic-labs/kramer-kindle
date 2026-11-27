"""The 66 books in order: code (USFM), name, the short name on the book grid,
and how many chapters. Facts about the Bible, not anyone's text; the page has
the same list in static/books.js (a test keeps the two alike)."""
from __future__ import annotations

BOOKS = (
    ("GEN", "Genesis", "Gen", 50), ("EXO", "Exodus", "Exod", 40), ("LEV", "Leviticus", "Lev", 27),
    ("NUM", "Numbers", "Num", 36), ("DEU", "Deuteronomy", "Deut", 34), ("JOS", "Joshua", "Josh", 24),
    ("JDG", "Judges", "Judg", 21), ("RUT", "Ruth", "Ruth", 4), ("1SA", "1 Samuel", "1 Sam", 31),
    ("2SA", "2 Samuel", "2 Sam", 24), ("1KI", "1 Kings", "1 Kgs", 22), ("2KI", "2 Kings", "2 Kgs", 25),
    ("1CH", "1 Chronicles", "1 Chr", 29), ("2CH", "2 Chronicles", "2 Chr", 36), ("EZR", "Ezra", "Ezra", 10),
    ("NEH", "Nehemiah", "Neh", 13), ("EST", "Esther", "Esth", 10), ("JOB", "Job", "Job", 42),
    ("PSA", "Psalms", "Ps", 150), ("PRO", "Proverbs", "Prov", 31), ("ECC", "Ecclesiastes", "Eccl", 12),
    ("SNG", "Song of Solomon", "Song", 8), ("ISA", "Isaiah", "Isa", 66), ("JER", "Jeremiah", "Jer", 52),
    ("LAM", "Lamentations", "Lam", 5), ("EZK", "Ezekiel", "Ezek", 48), ("DAN", "Daniel", "Dan", 12),
    ("HOS", "Hosea", "Hos", 14), ("JOL", "Joel", "Joel", 3), ("AMO", "Amos", "Amos", 9),
    ("OBA", "Obadiah", "Obad", 1), ("JON", "Jonah", "Jonah", 4), ("MIC", "Micah", "Mic", 7),
    ("NAM", "Nahum", "Nah", 3), ("HAB", "Habakkuk", "Hab", 3), ("ZEP", "Zephaniah", "Zeph", 3),
    ("HAG", "Haggai", "Hag", 2), ("ZEC", "Zechariah", "Zech", 14), ("MAL", "Malachi", "Mal", 4),
    ("MAT", "Matthew", "Matt", 28), ("MRK", "Mark", "Mark", 16), ("LUK", "Luke", "Luke", 24),
    ("JHN", "John", "John", 21), ("ACT", "Acts", "Acts", 28), ("ROM", "Romans", "Rom", 16),
    ("1CO", "1 Corinthians", "1 Cor", 16), ("2CO", "2 Corinthians", "2 Cor", 13), ("GAL", "Galatians", "Gal", 6),
    ("EPH", "Ephesians", "Eph", 6), ("PHP", "Philippians", "Phil", 4), ("COL", "Colossians", "Col", 4),
    ("1TH", "1 Thessalonians", "1 Th", 5), ("2TH", "2 Thessalonians", "2 Th", 3), ("1TI", "1 Timothy", "1 Tim", 6),
    ("2TI", "2 Timothy", "2 Tim", 4), ("TIT", "Titus", "Titus", 3), ("PHM", "Philemon", "Phlm", 1),
    ("HEB", "Hebrews", "Heb", 13), ("JAS", "James", "Jas", 5), ("1PE", "1 Peter", "1 Pet", 5),
    ("2PE", "2 Peter", "2 Pet", 3), ("1JN", "1 John", "1 Jn", 5), ("2JN", "2 John", "2 Jn", 1),
    ("3JN", "3 John", "3 Jn", 1), ("JUD", "Jude", "Jude", 1), ("REV", "Revelation", "Rev", 22),
)
OLD = 39                                     # the first 39 are the Old Testament
CODES = {b[0]: i for i, b in enumerate(BOOKS)}


def book(code: str):
    """The book's row, or None for a code that is not one of the 66."""
    i = CODES.get(code)
    return None if i is None else BOOKS[i]


def chapters(code: str) -> int:
    row = book(code)
    return row[3] if row else 0


def title(code: str, chapter: int) -> str:
    """'John 3', 'Psalm 23': how a chapter is named."""
    row = book(code)
    if not row:
        return ""
    return ("Psalm" if code == "PSA" else row[1]) + " %d" % chapter


def ref(code: str, chapter: int, verse: int) -> str:
    """'John 3:16'"""
    return "%s:%d" % (title(code, chapter), verse)
