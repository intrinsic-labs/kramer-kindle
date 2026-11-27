# kramer-kindle

A better home and app set for a jailbroken Kindle Paperwhite. Read, write notes,
play a puzzle, or open a Linux terminal from a touch-friendly launcher. Amazon’s
Books stays available underneath, and you can return to the stock home screen.

## What’s here

- **Home and the shared kit:** a launcher, common menus and controls for e-ink.
- **Reading and writing:** Notes, Reader for web pages and Hacker News, Bible,
  and Loom for branching writing with a language model.
- **Touch games:** Chess, 2048, Minesweeper and Sokoban.
- **Native games:** Snake, Simon Tatham’s Puzzles, and the Doom engine with
  Freedoom. Build these yourself; prebuilt game binaries are not included.
- **Linux tools:** an Alpine chroot, terminal, device and deployment scripts,
  and tests. Firmware, Linux images, model weights and commercial game data
  are not included. No ESV Bible text ships.

## Risks

Jailbreaking voids the warranty and can brick the device. Installation adds an
Alpine image, apps and scripts to USB storage; enabling Home at startup also
writes /etc/upstart/klinux-home.conf to the device’s root filesystem and changes
boot behaviour. Keep a USB backup of your documents and settings. Read the
[installation guide](docs/install.md) and its [undo and recovery steps](docs/install.md#undo-and-recovery)
before installing.

## Before you start

Tested on a **Kindle Paperwhite 4 (2018, `rex`), firmware 5.18.1.1.1,
build 476968**, with SpiderCat and Jobman. Other devices and firmware have not
been verified. You need an existing jailbreak, root SSH access, a USB cable,
and a Mac to run the helper scripts. Native game builds also need Docker.

Start with [installation and undo](docs/install.md), then
[build and install the native games](docs/games.md) or
[import your own Bible EPUB](docs/bible.md).
The installation guide identifies the configuration work still needed before a
fresh-device install; this is not yet a tested one-command installer.

## Screenshots

The games are captured on a Kindle Paperwhite 4. Notes, Reader and Loom are
rendered in a browser at the Kindle's size, with invented text.

| | | |
|---|---|---|
| ![Freedoom](docs/screenshots/freedoom.png)<br>Freedoom on the Doom engine, with touch controls. | ![Loopy](docs/screenshots/loopy.png)<br>Loopy, one of Simon Tatham's Puzzles. | ![Snake](docs/screenshots/snake.png)<br>Snake, a native game. |
| ![Chess](docs/screenshots/chess.png)<br>Chess against a built-in engine. | ![Sokoban](docs/screenshots/sokoban.png)<br>Sokoban: push crates onto goals. | ![Games](docs/screenshots/games.png)<br>The Games folder on Home. |
| ![Notes](docs/screenshots/notes.png)<br>Notes: editing a note. | ![Reader](docs/screenshots/reader.png)<br>Reader: a saved article. | ![Loom](docs/screenshots/loom.png)<br>Loom: a branching writing session. |

## Contributing and releases

Work lands on dev through pull requests. main holds tagged releases only:
releases merge dev into main and receive a vX.Y.Z Semantic Versioning tag.
Release candidates are tags, such as v1.0.0-rc.1. See
[contributing](CONTRIBUTING.md) for setup and [verification](VERIFY.md), the [changelog](CHANGELOG.md)
for changes, and [security](SECURITY.md) to report a vulnerability privately.

## License

Project work is [MIT licensed](LICENSE), copyright © 2026 Intrinsic Labs LLC.
[Third-party components](THIRD_PARTY.md) keep their own licenses and notices.
