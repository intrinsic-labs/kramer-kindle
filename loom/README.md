# The loom

Branching writing with a base model: one tree of text, many continuations. It runs inside the
Alpine image as `loom` (the keyboard version in the terminal) and `loom --touch` (the touch
page behind the Loom tile, port 8377). Its feature-map entries are `app.loom` and `sys.llm` in
[docs/feature-map.md](../docs/feature-map.md).

## Where things are

| Concern | Files |
|---|---|
| The tree, no I/O | `loomlib/tree.py` |
| Saving and loading (Janus's loom JSON shape, read and written without recursion) | `loomlib/store.py`, `loomlib/deepjson.py` |
| What a person does, from either screen | `loomlib/session.py` |
| Settings and every knob a person can turn | `loomlib/config.py`, `loomlib/params.py` |
| Choosing the model | `loomlib/models.py` |
| A new tree from a Notes note (read-only, `NOTES_DIR`) | `loomlib/notes.py`, `loomlib/opening.py` |
| System prompt for chat models | `loomlib/sysprompt.py` |
| Keeping the Kindle awake while it writes | `loomlib/busy.py` with `device/power/busy.sh` |
| Keyboard version | `loomlib/tui/` |
| Touch page: reader pages, hold, node menu, title edit, immersive | `loomlib/web/static/` (`pages.js`, `reading.js`, `apps/kit/hold.js` + helper `apps/relay/panel.py` (deploy copies both here), `nodemenu.js`, `titleedit.js`, `immersive.js`, `reading.css`, `fonts.css`) |
| Touch version: server, requests, page | `loomlib/web/server.py`, `loomlib/web/service.py`, `loomlib/web/state.py`, `loomlib/web/static/` |
| Engines | `loomlib/engines/` |

Engines:

- `local.py` keeps the model loaded in `llama-server` (`llamaserver.py`), started on a free port
  in its own session so it never outlives the loom (`spawn.py`); `oneshot.py` runs
  `llama-completion` per continuation when the server is missing.
- `openrouter.py` asks base models on the raw-prompt endpoint and others as chat; `wire.py` keeps
  HTTPS connections open; `catalog.py` keeps OpenRouter's model list in `~/.cache/loom`;
  `thinking.py` decides the reasoning each request asks for; `refusal.py` words an HTTP refusal.
- `remote.py` is any OpenAI-compatible completions URL; `fake.py` needs no model (tests, trying
  the page).

## On the device

- Launch: `device/launcher/Loom.sh` uses the shared page gate and can reuse the current page
  and helper. Going home preserves generation; switching apps waits for it to finish or be
  stopped. [Device lifecycle](../docs/device.md#last-app-lifecycle) owns closure and recovery.
- The touch helper answers `/api/state?wait=1` as soon as something changes and puts the local
  model down on idle Close, after ten idle minutes or when the helper is retired. Close during
  generation preserves it; Generate waits until an idle unload finishes. A busy page remains
  reachable after deploy so Stop is available. Hidden pages stop their
  live read and retry timer, then refresh on return.
- Trees: `~/looms` in the image (`LOOM_HOME`). Settings: `~/.config/loom/config.json`
  (`LOOM_CONFIG`). A tree or config that can't be read is moved aside with `.bad` added to its name, and the loom starts fresh or with the defaults.
- The OpenRouter key: `~/.config/loom/openrouter.key` in the image, mode 600, put there with
  `pbpaste | bin/put-openrouter-key`. Never print or commit it.
- Binaries: `/mnt/us/klinux/bin/llama-completion` and `llama-server` beside it (`llm/build.sh`,
  `bin/kindle-put`). Models: `/mnt/us/klinux/models/*.gguf` (`device/llm/fetch-models.sh`).
  `local.server_flags` in the config is where extra `llama-server` flags go.
- Logs: `/tmp/loom-touch.log` on the Kindle.

## Speed on the device

Measured with `llm/measure.py` inside the image, one thread, model kept loaded: SmolLM2-135M
reads a prompt at 0.55–0.7 s and writes at 0.8–1.0 s per token; Falcon-H1-Tiny-90M reads at
0.26–0.35 s and writes at 0.44 s. With memory full, the model's pages are dropped and read back,
and writing slows to 2–8 s per token. The server keeps the prompt cached, so only new text is
read. `-lm none` in `local.server_flags` loads slower and changes neither speed once warm.

## Testing

`cd loom && python3 -B -m unittest discover -s tests`. To try the page on the Mac, see
[docs/testing.md](../docs/testing.md#web-pages-in-a-headless-browser) (`--engine fake`).
