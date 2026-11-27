# Open-source 3D and pseudo-3D games for the Kindle (Paperwhite 4)

Researched 2026-11-24. Web search plus the kramer-kindle docs (`docs/device.md`, `docs/feature-map.md`, `games/doom/`).
Search snippets were not all verified against project pages. Items marked (unverified) rest on background knowledge or one secondary source.

## Baseline: what the Kindle is and what Doom proved

- One Cortex-A9 core (i.MX6 SoloLite, NEON), 491 MB RAM with about 170 MB free under Amazon's UI, zram swap.
- 1072x1448 e-ink with 16 greys. No GPU and no OpenGL, so only software rendering is realistic.
- Doom is drawn to the top of the screen through FBInk, with a touch pad underneath. There is no sound. Gamma, contrast and frame time are tunable (`DOOM_GAMMA`, `DOOM_CONTRAST`, `DOOM_FRAME_MS`).
- The Doom port gives a reusable shell: Docker cross-build, `games/kindle/` e-ink and touch layer, launcher tile, WAD fetch script. Any SDL-less or software-framebuffer engine in the Doom family or a similar C engine can reuse it.
- The real bottleneck is not CPU for 1990s engines. It is e-ink refresh and latency, so slow-paced games win.
- Repo rule: ship only genuinely open content, keep the licence beside it, never commit game data. Shareware data that is not under a free licence has to be fetched at deploy time like `bin/put-doom`, not bundled.

## Table

Effort is relative to Doom (1 = same as Doom, since the shell exists). CPU and RAM figures are rough estimates from the original system requirements (unverified).

| Candidate | Code licence | Data and licence | Renderer | CPU / RAM vs Kindle | E-ink suitability | Touch feasibility | Effort | Verdict |
|---|---|---|---|---|---|---|---|---|
| Heretic / Hexen (Chocolate or Crispy Heretic/Hexen, or the Doom-family forks) | GPL-2 | Heretic shareware (`heretic1.wad`) and Hexen demo are not free-licence data. No Freedoom-style free set. Heretic has no free replacement; Freedoom is Doom only | Software only (Doom engine derivative) | 486-class; 8-32 MB. Easily fits. Hexen levels are bigger, so give it more heap, as `-mb 16` already does for Freedoom | Same as Doom: fast action but with a slow pace if the player rations shots. Hexen is slower paced (hub puzzles) | Same pad as Doom, plus inventory and fly/use keys, which Heretic needs. Hexen adds jump and class select | 1.5 (low). Very close to Doom. Needs extra pad buttons for the inventory | Good fit, if shareware or owned data is accepted. Heretic first |
| Wolfenstein 3D: Wolf4SDL | GPL-2 (original id source under GPL or id licence) | Shareware episode freely available but not under a free licence; full game proprietary. Debian treats the data as non-free. Free total conversions exist (unverified) | Software raycaster, 320x200, 8-bit | Runs on a 286/386. Tiny. 1-4 MB. The Kindle has far more than it needs | Good: grid-based movement, low frame rate is acceptable, few moving things | Easy. Four-direction pad, fire, open door | 1 (low). Depends on SDL, so needs a thin SDL-to-FBInk shim or a patched video layer | Good fit |
| ECWolf | GPL-2 (dual with original non-commercial licence) | Needs Wolf3D / Spear / Noah's Ark data; GPL covers code only. Supports the free "Blake Stone" and others only with their data | Software (SDL2 optional OpenGL) | Heavier than Wolf4SDL (ZDoom-derived, C++, SDL2). Still fine on RAM; single core may stutter at high res | Same as Wolf4SDL | Same, plus its own menu system, which suits touch | 2. SDL2 and C++ toolchain | Maybe. Prefer Wolf4SDL; ECWolf only if mods or Blake Stone are wanted |
| Quake: TyrQuake or software-only engines (SDLQuake, Quakespasm software forks) | GPL-2 | Shareware `pak0.pak` is redistributable only unmodified and as the shareware package (licence terms unverified). LibreQuake is the free data set: BSD-3 with some GPL and CC0 parts, still a beta with placeholders | TyrQuake and SDLQuake have a software renderer. Avoid the GL path | Original needs a Pentium 75 and 8 MB, so it is plausible on a 1 GHz A9 at low resolution. Full 3D and heavy fill rate at 320x200 and up, fine at 8-bit. Budget 32-64 MB | Poor: fast and twitchy, needs smooth motion. Poor with e-ink latency. Better as a slow stroll | Hard. Needs mouse-look. A virtual pad can do strafe and turn only; no look controls | 3 (high). Larger engine, 8-bit palette conversion to 16 greys, and a bigger save/heap story | Maybe. Technically doable but not a good fit for e-ink or touch |
| Aleph One (Marathon trilogy) | GPL-3 | Marathon data free to redistribute for non-profit but with no formal open licence; bundled with Aleph One releases since 2011 and on Steam. Not an OSI licence | SDL, OpenGL or software; a software mode exists (unverified for current builds) | 1990s Mac engine; modest. Aleph One itself is heavier (SDL2, C++, many libs) | Moderate. Marathon is slower and has terminals to read and puzzles. Terminals read well on e-ink | Medium. Needs look and strafe, plus terminal interaction. Terminals suit touch | 3. Big C++ stack, SDL2 and many dependencies | Maybe. Interesting story-led game, but a heavy port |
| Descent: DXX-Rebirth (D1X / D2X) | GPLv3 on the contributors' work; original source under Parallax's own licence. Debian treats the engine as non-free | Shareware data is "freely distributable in UNMODIFIED FORM, no fees" per a 2005 SUSE-quoted text (dated). Full game proprietary | Mainly OpenGL. A software mode is not confirmed | 6-DOF and needs strong fill rate. The A9 without GPU is too slow for smooth play | Very poor: constant full-screen motion, 6-DOF | Poor. 6-DOF needs many axes | 4+ | No |
| Duke Nukem 3D: EDuke32 / Build engine ports (also Blood, Shadow Warrior, Rise of the Triad) | GPL-2 (Build engine is its own licence, with source released; ROTT source GPL) (unverified) | Duke3D shareware episode is not freely licensed. Fan or free total conversions exist (unverified). No Freedoom-class data set | Software Build renderer plus optional OpenGL | A 486/Pentium game. Fits | Moderate to poor: fast shooter | Medium: needs vertical look, jump, crouch | 2-3. Build-engine ports are larger | Maybe, low priority |
| Cube / Sauerbraten / Cube 2 | zlib for the engine | Free data (zlib or CC mix) | OpenGL only | Needs a GPU; far too heavy | Poor | Medium | Very high | No |
| Open-source Eye of the Beholder / Dungeon Master style crawlers (Spectalum for EOB2, ScummVM EOB, Open Dungeon Crawler 3D) | GPL-2 (Spectalum, Open Dungeon Crawler 3D); ScummVM GPL-3 | EOB data is proprietary (needs original files), though ScummVM lists a freeware Dungeon Master-like release (unverified). Open Dungeon Crawler 3D has its own game data under GPL-2 (check) | Software, tiny sprite and tile blits, no 3D hardware | Tiny. Tens of MB at most | Excellent: turn-based grid movement, static screens, redraw only on step | Excellent. Tap to step, turn, interact, inventory by tapping. Natural for touch | 1-2. Simple grid renderer. ScummVM is larger, though | Good fit if a game with free data is found. See "Gaps" |
| Chocolate/Crispy Doom | GPL-2 | Freedoom (BSD-3) | Software | Already proven | Already known | Done | 0 | Already running (Crispy features such as freelook and better UI may help the current port) |
| Open raycasters / hobby 3D games (e.g. small GPL raycaster engines, itch.io Wolf-style tech demos) | Varies | Usually self-contained, free or CC | Software raycast | Trivial | Good if turn-based | Easy | Varies | Maybe; hand-pick |

## Recommendation (top 3)

1. **Wolf4SDL with the shareware episode (or a free total conversion).** Smallest engine, software raycaster, grid movement, trivially fast on an A9, and it needs only a four-way pad plus fire/use. Licence is GPL for code; data is fetched at deploy time like `bin/put-doom` and never committed. Cleanest next port after Doom.
2. **Heretic (then Hexen) via a Chocolate/Crispy-Doom-family port.** It is the same engine family as the existing Doom port, so the pad, framebuffer layer, memory flags and WAD fetch script carry over. Extra work is inventory and flight controls. Hexen's hub puzzles are slower paced and suit e-ink. Data is shareware or owned, not free.
3. **A turn-based grid dungeon crawler (Eye of the Beholder style).** The best fit for e-ink and touch in principle: it only redraws on a step, and tapping is the natural input. The catch is data. Spectalum and ScummVM need the original game files, and I did not find a mature open-source crawler with a free data set. Worth a short follow-up search (below), or building a small one over the existing FBInk layer.

Everything else (Quake, Descent, Cube, Marathon, Build games) is either too fast for e-ink, needs mouse-look or 6-DOF that touch handles badly, needs OpenGL, or is a large C++/SDL2 port for little gain.

## Gaps and cautions

- No free data set exists for Heretic, Hexen, Wolf3D or Descent. Freedoom covers only Doom. LibreQuake covers Quake but is a beta with placeholders.
- Shareware data is typically "distribute unmodified, no fee", which is not an open licence. Under the repo's "genuinely open content" rule, treat it as fetch-at-deploy, never bundled, and check redistribution terms before including it. The Doom port already does this with `doom1.wad`.
- Not verified: current status of ECWolf's Blake Stone support, whether Aleph One still has a working software renderer, EDuke32's and ROTT's data terms, any free-data dungeon crawler. I did not test performance on the device.
- Follow-up worth doing: search for open dungeon crawlers with free assets (e.g. on libregamewiki.org) and for SDL-to-FBInk shims to see how much Wolf4SDL needs.

## Sources

- Wolf4SDL: https://github.com/fabiangreffrath/wolf4sdl and Debian copyright https://sources.debian.org/src/wolf4sdl/1.7%2Bsvn262%2Bdfsg1-4/debian/copyright
- ECWolf: https://maniacsvault.net/ecwolf/wiki/Source_code and https://www.zdoom.org/wiki/ECWolf and https://docs.libretro.com/library/ecwolf/
- Aleph One and Marathon: https://www.engadget.com/2011/12/01/marathon-trilogy-now-free-through-open-source-project/ and https://chromium.googlesource.com/chromiumos/overlays/portage/+/master/licenses/bungie-marathon and https://wiki.opensuse.org/Aleph_One
- DXX-Rebirth: https://mirrors.kernel.org/gentoo-portage/licenses/DXX-Rebirth and https://listman.redhat.com/archives/fedora-extras-list/2005-April/002875.html and https://metadata.ftp-master.debian.org/changelogs/non-free/d/d1x-rebirth/testing_copyright
- LibreQuake: https://libregamewiki.org/LibreQuake and https://www.gamingonlinux.com/2024/09/librequake-aims-to-create-a-completely-free-quake-alternative-compatible-with-mods and https://dfsg-new-queue.debian.org/reviews/librequake
- Heretic/Hexen: https://manpages.debian.org/unstable/chocolate-doom/chocolate-heretic.6.en.html and https://manpages.debian.org/jessie/chocolate-doom/chocolate-hexen.6.en.html and https://doomwiki.org/wiki/HEXEN.WAD and https://sources.debian.org/src/crispy-doom/7.1-1/NEWS.md
- Dungeon crawlers: https://sourceforge.net/projects/spectalum/ and https://sourceforge.net/p/opendc3d and https://www.scummvm.org/news/20121130/ and https://mindwerks.net/projects/thirdeye/
- Kindle side: `docs/device.md`, `docs/feature-map.md` (Doom, Freedoom) in this repository.
