#!/usr/bin/env python3
"""Generate committed app registries; --check rejects stale output without writes."""
import argparse
import os
from pathlib import Path
import sys

from manifest import load, outputs

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--extra-root', action='append', default=[])
    parser.add_argument('--output-root', type=Path)
    args = parser.parse_args()
    extras = args.extra_root + [p for p in os.environ.get('KINDLE_EXTRA_APPS', '').split(os.pathsep) if p]
    # Checks certify the committed core, independently of a developer's extensions.
    if args.check:
        extras = []
    if extras and args.output_root is None:
        parser.error('extra apps require --output-root (never write private registries into core)')
    destination = args.output_root or ROOT
    if extras and (destination.resolve() == ROOT or ROOT in destination.resolve().parents):
        parser.error('extra app output must be outside the source tree')
    try:
        generated = outputs(load(ROOT, extras), ROOT)
    except ValueError as error:
        parser.error(str(error))
    stale = []
    for name, content in generated.items():
        path = destination / name
        if not path.exists() or path.read_text() != content:
            if args.check:
                stale.append(name)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
    if stale:
        sys.exit('Stale manifest output: ' + ', '.join(stale))


if __name__ == '__main__':
    main()
