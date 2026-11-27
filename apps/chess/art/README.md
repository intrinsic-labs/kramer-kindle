# Chess artwork

Original Staunton-inspired geometry drawn for kindle-terminal, copyright
Intrinsic Labs LLC. The twelve SVG sources and their generated PNGs use the
[project MIT license](../../../LICENSE). No chess font, traced outline, downloaded
piece set or third-party artwork is used.

Each source is a 112-unit square with a shared baseline. Per-piece transforms
preserve the original contours while sizing the king and queen to about 88% of
a portrait board square, with the pawn about 68% of the king's height. Stroke
widths compensate for both those transforms and the page's image sizing;
rendered lines stay about 2.3 px in portrait and 1.8 px in landscape.
Turned stems and stepped plinths unify the set; a cross, five-point crown, split
mitre, horse profile, battlements and round head distinguish the six pieces.
White pieces have white bodies and black contours; black pieces use the same
silhouettes with white incised details. The restrained contours follow Home's
moon and cloud line work without adding texture at board scale.

From the repository root, using the installed Playwright and headless Chromium
found by the browser test harness:

```sh
node apps/chess/art/render.js
```

Set `CHROME` to a headless Chromium executable to select a specific version.
The renderer writes the twelve same-named 112×112 RGBA PNGs into
`apps/chess/static/pieces/`. It rasterizes at native size, snaps faint and nearly
solid coverage, and quantizes grey and alpha to sixteen steps. There is no blur,
shadow, resampling pass or dithering. The page scales them to the sizes in
`apps/chess/static/language.css`; the cell borders in `static/style.css` reserve
room for selection and move marks. The letter fallback remains available.

To refresh generated kit assets locally and capture synthetic browser evidence
without a server or device, run the asset-copy command in
[testing.md](../../../docs/testing.md#shared-asset-copies-and-export-checks), then:

```sh
node apps/chess/art/shots.js /absolute/path/to/output
```

This saves opening and midgame boards at 1072×1448, a landscape board, a 3×
nearest-neighbour enlargement of the opening back rank, and a 3× contact sheet
of all twelve pieces. It also writes `portrait-fill.json`, measuring each piece's
nontransparent pixels at the actual CSS image size against the full square
height, including its border. The capture checks height ratios, width limits,
centering and the shared baseline. The midgame follows legal moves without
captures, so both
colours retain every type. Saved evidence is quantized to sixteen greys. Inspect
all images; browser captures establish layout and legibility, not physical
e-ink repaint behavior.
