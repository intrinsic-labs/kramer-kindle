# Using kramer-kindle

Type `guide` in the terminal to read this on the Kindle.

## Opening things

Everything is on the launcher, and an entry in the Kindle library: under
Work, Notes, Reader, Loom, Terminal and Bluetooth; in the
**Games** folder (tap it for its list), Doom, Freedoom, Freedoom 2, Snake,
Chess, Mines, 2048, Sokoban and Puzzles; under Books, Bible and Books. Tap one to open it. **Home** in the library brings the launcher back.

- Touch apps close with their **×** and
  come back to the launcher.
- The terminal closes when you detach (`Ctrl-b d`) or exit the last shell.
  Detaching keeps everything in it running; `exit` ends it.

## Keyboard

The MX Mechanical is paired on its Easy-Switch **slot 2**.

1. Open **Bluetooth** (BT Manager) and turn Bluetooth on. Nothing else
   turns it on: a keyboard search slows the Kindle and knocks Wi-Fi over.
2. Press the slot 2 key. It connects in a few seconds.
3. Press your Mac's slot to go back. Stop in BT Manager turns Bluetooth off.

To pair a different keyboard: open **BT Manager** in the library, put the
keyboard in pairing mode, tap **Scan for Devices** and pick it.

## The terminal (tmux)

You land in a tmux session called `main`. The prefix is `Ctrl-b`.

| Keys | Does |
|---|---|
| `Ctrl-b c` | new window |
| `Ctrl-b n` / `p` | next / previous window |
| `Ctrl-b %` / `"` | split side by side / top and bottom |
| `Ctrl-b` arrow | move between panes |
| `Ctrl-b [` | scroll back (arrows or PgUp, `q` to leave) |
| `Ctrl-b d` | detach: back to the Kindle, session keeps running |

It is Alpine Linux. `apk add <package>` installs more. Python 3, git, htop
and `tcc` (a small C compiler) are there.

## Commands made for this Kindle

| Command | Does |
|---|---|
| `light`, `light 12`, `light up`, `light off` | front light, 0 to 24 |
| `awake on` / `awake off` | keep the Kindle awake through a long job with no typing |
| `ssh your-mac` | the Mac, over Tailscale, from anywhere |
| `llm "question"` or `llm` | the tiny on-device model (slow, and not smart) |
| `tldr tar`, `tldr -l` | short examples for a command, offline |
| `man tar` | manual pages, offline |
| `w3m <url>` | text web browser |
| `nvim` | editor, below |
| `loom` | the keyboard loom |
| `guide` | this page |

## Neovim

`nvim` alone opens a file tree; Enter opens a file. Leader is **Space**.

| Keys | Does |
|---|---|
| `Space w` / `Space q` | save / close window |
| `Space v` / `Space s` | split side by side / top and bottom |
| `Space Tab` | next window |
| `Space b` / `n` / `p` | pick / next / previous buffer |
| `Space l` | full redraw, clears e-ink ghosting |
| `Space ?` | list these |

## Reader: Hacker News and saved pages

Tap **Reader**.

- **News** is the Hacker News front page. Tap a story to read it as plain
  text; tap its comment count for the thread. **Save** keeps a story in Saved.
- **Saved** holds your pages. It remembers your page in each one.
- **Turning pages:** tap the left third of the page for the previous page
  and the right third for the next, as in the Bible and Loom. The middle
  does nothing, and links and buttons keep their own taps. Holding a finger
  down or dragging along the text turns nothing.
- **Full page:** the page number at the bottom turns it on and off. In it
  the same edges turn the page, and a tap along the top brings the buttons
  back.
- Markdown pages (a `.md` link, or text served as plain text) show their
  tables as tables.

To send a page to the Kindle, bookmark it into a folder named **Kindle** in
Safari or Brave, on the phone or the Mac. It appears in Saved the next time
you open Reader (or tap **Fetch**). To take it off, delete the bookmark.

- Brave only syncs bookmarks to the Mac while Brave is open there.
- Pages behind a login, PDFs and pages built by JavaScript won't read.
- From a Mac terminal, `bin/kindle-save <url>` sends one without a bookmark.

## From the Mac

In your checkout of this repository:

| Command | Does |
|---|---|
| `bin/k` | SSH into the Kindle over Tailscale, while an app is open |
| `bin/deploy` | copy the project to the Kindle |
| `bin/kindle-save <url>` | send a page to Reader without bookmarking it |

## Battery

- A terminal left open lets the Kindle sleep after ten minutes without a key.
  `awake on` holds it awake.
- Three minutes after you leave the terminal or a touch app, Tailscale
  stops; the apps' helpers stop a quarter of an hour later. They start again
  when you open one.
- The local model and Wi-Fi are the big drains while awake. For reading
  books, airplane mode gives the battery life a Kindle normally has.
- `cat /mnt/us/klinux/battery.log` shows the level every ten minutes while
  one of these was open.

## When something is off

- **Screen ghosting:** `Ctrl-l` in a shell, `Space l` in Neovim.
- **Touch does nothing:** Jobman is open underneath. Open it and close it
  with its **X**.
- **Terminal shows gibberish after a crash:** type `reset` and Enter.
- **Don't plug into a computer with the terminal open.** USB mode pulls the
  storage out from under Linux. Close the terminal first.
