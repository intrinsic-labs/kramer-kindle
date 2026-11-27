#!/usr/bin/env python3
"""Build the shared kit’s monochrome Noto Emoji subset (SIL OFL 1.1).

Source: https://github.com/google/fonts/tree/main/ofl/notoemoji
Docs: https://fonttools.readthedocs.io/en/latest/varLib/instancer.html
      https://fonttools.readthedocs.io/en/latest/subset/index.html
Run: uvx --with fonttools python tools/build-emoji-font.py /tmp/emo/dl/NotoEmoji.ttf
The committed TTF needs no fontTools at runtime or in CI.
"""
import argparse
import json
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]


def build(source, output):
    glyphs = json.loads((ROOT / "tools/emoji-glyphs.json").read_text())
    font = TTFont(source, recalcTimestamp=False)
    font = instantiateVariableFont(font, {"wght": 600}, inplace=True)
    cmap = font.getBestCmap()
    mapping = {0xe000 + i: cmap[code] for i, code in enumerate(glyphs)}
    assert set(mapping) == set(range(0xe000, 0xe020)), "32 stable BMP slots required"
    assert len(set(mapping.values())) == 32, "each icon needs its own glyph"
    options = subset.Options()
    options.layout_features = []  # no emoji sequence substitutions in the PUA font
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    cutter = subset.Subsetter(options=options)
    cutter.populate(glyphs=mapping.values())
    cutter.subset(font)
    # Format 4 is the BMP cmap old WebKit already uses for our other icon font.
    font["cmap"].tables = []
    for platform, encoding in ((0, 3), (3, 1)):
        table = CmapSubtable.newSubtable(4)
        table.platformID, table.platEncID, table.language = platform, encoding, 0
        table.cmap = mapping.copy()
        font["cmap"].tables.append(table)
    font["OS/2"].recalcUnicodeRanges(font)  # advertise BMP private use, not the source emoji ranges
    for record in font["name"].names:
        value = {1: "Kit Emoji", 2: "Regular", 3: "Kit Emoji 600",
                 4: "Kit Emoji", 6: "KitEmoji"}.get(record.nameID)
        if value:
            record.string = value.encode(record.getEncoding())
    font.save(output)
    # Verify the actual saved font, rather than just the intended mapping.
    with TTFont(output) as saved:
        got = saved.getBestCmap()
        assert set(got) == set(mapping), "saved cmap differs from the icon table"
        assert all(saved.getGlyphID(got[c]) != 0 for c in mapping), "missing PUA glyph"
        assert "fvar" not in saved, "font must be a static weight-600 instance"
    assert output.stat().st_size < 100_000, "icon subset unexpectedly large"
    print("{}: {} glyphs, {} bytes".format(output, len(mapping), output.stat().st_size))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "apps/kit/fonts/Emoji.ttf")
    args = parser.parse_args()
    build(args.source, args.output)
