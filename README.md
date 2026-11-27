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

## Screenshots to add

These are placeholders for real device captures, not supplied images:

- Home: app shelves and Games folder
- Home: light and rotation controls
- Notes: a note open for editing
- Reader: a saved article
- Bible: a chapter with footnotes
- Loom: a branching writing session
- Chess and Sokoban: a game in progress
- Puzzles: chooser and puzzle board
- Snake and Freedoom: touch controls
- Terminal: Alpine and tmux

## License

Project work is [MIT licensed](LICENSE), copyright © 2026 Intrinsic Labs LLC.
[Third-party components](THIRD_PARTY.md) keep their own licenses and notices.
