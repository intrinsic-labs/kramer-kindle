"""python3 -m reader.extract <url> [--json]: fetch a page and show what the reader would."""
from __future__ import annotations

import json
import sys

from ..articles import read
from ..errors import ReadError

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    try:
        page = read(args[0])
    except ReadError as err:
        print("FAILED:", err)
        sys.exit(1)
    if "--json" in sys.argv:
        print(json.dumps(page, indent=1, ensure_ascii=False))
    else:
        print("title:", page["title"], "\nsite: ", page["site"], "\nblocks:", len(page["blocks"]),
              "chars:", sum(len(b["t"]) for b in page["blocks"]))
        for b in page["blocks"][:int(next((a[4:] for a in sys.argv if a.startswith("--n=")), 14))]:
            print("  [%s] %s" % (b["k"], b["t"][:150]))
