"""Simon Tatham's manual (puzzles.but, Halibut source) to plain how-to text.

The rules of a puzzle are the opening of its chapter, before its first
section. This keeps them close to word for word: markup removed, bullets
kept, diagrams (code blocks), credits and bibliography left out. Colour
words that mean nothing on a grey screen are reworded by reword.py.

    extract.py puzzles.but out-folder      one <puzzle>.txt for each puzzle

Output format (UTF-8, read by games/puzzles/src/helpdoc.c), one block a line:
"# Title" first, then paragraphs; a line starting "- " is a bullet; a line
starting "## " a heading. Blank lines are only for reading.
"""
import os
import re
import sys

from reword import GREY, HOLD, REWORD, TOUCH, WHAT
from puzzles import MARKS, PUZZLES

SYMBOLS = {"dash": "\u2013", "by": "\u00d7", "times": "\u00d7", "minus": "\u2212", "divide": "\u00f7"}
# Sentences about who thought of a puzzle and where it was first seen, not how it is played.
HISTORY = re.compile(
    r"contributed to this collection|^Credit for|^Thanks (also )?to|^I (first |originally |also )?(saw|believe|developed|might|think|don't know)"
    r"|^This is another one I|^This one was a (Java|Flash)|^This (puzzle|game)[^.]* (is|was) (widely |also )?(credited|originally|invented|created)"
    r"|^\(in Japanese\)$|^\(Note: the Windows|^Windows|^This (game|puzzle) is variously known|^This game needs no introduction"
    r"|^The old ones are the best|was (created|invented) by|^Acornsoft|^See( for [^.]*)?\.$|^I('ve| have) "
    r"|^Howard Garns|brought to my attention|^At the time of writing|Main Gyro Chamber|^Unlike Puzzle Palace|^A more elaborate treatment"
    r"|^The concept of a four|^I thought I was|^So this might be|I don't know who first|^Colour design by|^The implementation is loosely", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\u201c(])")


def chapters(source):
    """{id: (title, intro lines)} for each \\C chapter."""
    out = {}
    for part in re.split(r"(?m)^(?=\\C\{)", source):
        m = re.match(r"\\C\{(\w+)\}\s*(.*)", part)
        if not m:
            continue
        intro = re.split(r"(?m)^\\H\{", part, maxsplit=1)[0]
        out[m.group(1)] = (plain(m.group(2)), intro.split("\n", 1)[1] if "\n" in intro else "")
    return out


def plain(s, titles=None):
    """Inline markup to text."""
    s = re.sub(r"\\#\{[^{}]*\}", "", s)                       # comments
    s = re.sub(r"\\I\{[^{}]*\}", "", s)                        # index entries
    s = re.sub(r"\\u([0-9A-Fa-f]{4})\{[^{}]*\}", lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r"\\(dash|by|times|minus|divide)(?![A-Za-z])", lambda m: SYMBOLS[m.group(1)], s)
    s = re.sub(r"\\\.", "", s)                                  # \. : an empty joiner
    for _ in range(8):                                          # innermost first
        s = re.sub(r"\\(?:ii|i|e|cw|c)\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\q\{([^{}]*)\}", "\u201c\\1\u201d", s)
        s = re.sub(r"\\cq\{([^{}]*)\}", "\u2018\\1\u2019", s)
    s = re.sub(r"\\ii\\e\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\k\{([^{}]*)\}", lambda m: (titles or {}).get(m.group(1), ""), s)
    s = s.replace("\\\\", "\\")
    return re.sub(r" +", " ", s).strip()


def blocks(intro, titles):
    """Paragraph strings; bullets start with '- '."""
    out, para, bullet = [], [], False
    def flush():
        nonlocal para, bullet
        if para:
            out.append(("- " if bullet else "") + plain(" ".join(para), titles))
        para, bullet = [], False
    for line in intro.split("\n"):
        if re.match(r"\\(cfg|B|W|IM|I)\{", line) or line.startswith("\\c ") or line.strip() in ("\\lcont{", "}"):
            if not line.startswith("\\c "):
                flush()
            else:
                flush()
                out.append("\0diagram")                          # a drawn diagram: dropped below
            continue
        if not line.strip():
            flush()
        elif line.startswith("\\b"):
            flush()
            bullet = True
            para.append(line[2:].strip())
        else:
            para.append(line.strip())
    flush()
    return out


def tidy(paras):
    out = []
    for p in paras:
        if p == "\0diagram":
            if out and out[-1].endswith(":"):
                out.pop()                                       # "Here is a diagram:"
            continue
        p = re.sub(r"\s*\(\s*\)", "", p)                         # a reference that went
        p = re.sub(r"\b(\w+) \((?:see )?\1\)", r"\1", p)            # "Net (see Net)"
        p = re.sub(r" +([.,;:)])", r"\1", p).strip()
        if not p.startswith("- "):
            p = " ".join(s for s in SENTENCE.split(p) if not HISTORY.search(s))
        if p:
            out.append(p)
    return out


def reword(name, text):
    for old, new in REWORD.get(name, []):
        if old.startswith("\u00b6"):
            lines = text.split("\n")
            kept = [l for l in lines if not l.startswith(old[1:])]
            if len(kept) == len(lines):
                raise SystemExit("reword for %s does not apply (the manual changed?): %r" % (name, old))
            text = "\n".join(kept)
        elif old.startswith("~"):
            text = text.replace(old[1:], new)
        elif old not in text:
            raise SystemExit("reword for %s does not apply (the manual changed?): %r" % (name, old))
        else:
            text = text.replace(old, new)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def touch_bullets(name):
    hold = "hold"
    out = []
    for b in TOUCH.get(name, []):
        b = b.replace("{what}", WHAT.get(name, "")).replace("{Hold}", hold[0].upper() + hold[1:]).replace("{hold}", hold)
        out.append("- " + b)
    if MARKS[name]:
        out.append("- " + HOLD)
    out.append("- " + GREY)
    return "\n\n".join(out)


def page_text(name, title, paras):
    body = reword(name, "\n\n".join(paras))
    return "# %s\n\n%s\n\n## On the Kindle\n\n%s\n" % (title, body, touch_bullets(name))


def main(source_path, out):
    source = open(source_path, encoding="utf-8").read()
    chs = chapters(source)
    titles = {k: v[0] for k, v in chs.items()}
    os.makedirs(out, exist_ok=True)
    for name in PUZZLES:
        if name not in chs:
            raise SystemExit("no chapter for %s in the manual" % name)
        title, intro = chs[name]
        text = page_text(name, title, tidy(blocks(intro, titles)))
        with open(os.path.join(out, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(text)
    print("wrote %d how-to texts to %s" % (len(PUZZLES), out))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
