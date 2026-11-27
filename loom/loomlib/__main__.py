"""loom [name]        open (or start) a tree in the terminal
loom --touch [name]  serve the touch screen version instead
loom --list        the trees there are
loom --notes       the notes there are to start from (the Notes app's folder, NOTES_DIR)
loom --from-note FILE.md  start a new tree whose opening is a copy of that note (the note is not touched)
loom --model X     write with X from now on: an OpenRouter id, "local", or a .gguf file here
loom --models [word]  OpenRouter's models (raw marks those that continue raw text)
loom --set         the settings; loom --set temperature 1.1 changes one
loom --engine X    local | openrouter | remote | fake, for this run"""
from __future__ import annotations

import sys

from . import config, engines, models, notes, opening, params, store
from .session import Session


def main(argv) -> int:
    settings = config.load()
    args = list(argv)
    if "--engine" in args:
        at = args.index("--engine")
        settings["engine"] = args[at + 1]
        del args[at:at + 2]
    if "--models" in args:
        word = (args[args.index("--models") + 1:] or [""])[0]
        print("\n".join("%-52s %s" % (m["id"], "raw" if m["open"] and m["raw"] else "")
                        for m in models.catalog().models() if word in m["id"]))
        return 0
    if "--set" in args:
        rest = args[args.index("--set") + 1:]
        if len(rest) >= 2 and rest[0] in params.BY_KEY:
            settings[rest[0]] = params.BY_KEY[rest[0]].clean(rest[1])
            config.save(settings)
        print("\n".join("%-20s %s" % (k.key, k.shown(settings.get(k.key))) for k in params.KNOBS))
        return 0
    chosen = None
    if "--model" in args:
        at = args.index("--model")
        chosen = args[at + 1]
        del args[at:at + 2]
    if "--list" in args:
        print("\n".join(store.names()) or "no trees yet: loom <name> starts one")
        return 0
    if "--notes" in args:
        print("\n".join("%-40s %s" % (n["id"], n["title"]) for n in notes.listing()) or "No notes yet")
        return 0
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    touch = "--touch" in args
    if touch:
        args.remove("--touch")
    start = None
    if "--from-note" in args:
        at = args.index("--from-note")
        try:
            whole = notes.read(args[at + 1] if at + 1 < len(args) else "")
            start, _ = opening.fit(whole)
        except notes.NoteError as err:
            print(err)
            return 1
        if not start.strip():
            print("That note is empty.")
            return 1
        del args[at:at + 2]
        args = [store.fresh_name(whole)]
    known = store.names()
    name = args[0] if args else (known[0] if known else "first")
    session = Session(name, engines.build(settings), settings)
    if start:
        session.write(start)
    if chosen:
        models.choose(session, chosen)
    if touch:
        from .web.server import serve
        serve(session)
        return 0
    from .tui.app import main as run
    try:
        run(session)
    finally:
        session.flush()                # the place last moved to
        session.engine.close()         # the model server is not left holding memory
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
