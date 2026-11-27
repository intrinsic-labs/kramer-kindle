# External apps and local configuration

The public repository is the platform everyone deploys. Additional repositories contain
only apps, their launcher wrappers, app tools and documentation. They do not fork the kit,
relay, Home, device scripts or deploy tooling.

Set `KINDLE_EXTRA_APPS=/path/one:/path/two`, or pass repeatable `--extra-root` to
`apps/generate_manifests.py` and `tools/stage-deploy`. Each root contains
`apps/<id>/manifest.json`, the app package and `static/` page. A root may also contain
`device/launcher/<entry>.sh`; a web app without a wrapper gets the standard launcher.
Every root shares duplicate ID, library-entry, shelf-slot and port validation, including
the reserved controls port 8382. Roots with no manifests and repeated roots fail.
App IDs must match their package directory. Extra apps cannot overwrite platform files.

The generator’s committed output is always core-only. `--check` ignores local extensions
and checks that output; normal generation with extensions requires `--output-root` outside
the checkout. Deploy uses a fresh temporary directory, generates the complete Home, kit
and shell registries there, copies declared assets, and uploads that tree. It removes
staging afterwards. `tools/stage-deploy <new-directory>` performs exactly the preparation
without SSH, holds, or any device command. Its destination must be outside the checkout.

## Manifest capabilities

- `retain_helper: true`: do not stop this helper on hidden-page cleanup, warm-helper
  trimming or deploy. On next open, close the old page, fence writes and wait for a new
  relay key before replacing obsolete code. Protected ports come from the registry.
- `activity_lease: true`: start the controls helper even from a Books/library launch.
  The app can renew `/typing?to=1` and release `/typing?to=0`. This expiring composer
  hold is separate from the user’s STAY AWAKE switch and file-transfer hold.
- `kit_card: true`: F9 chevron dispatch opens the shared controls card in this page.
  Unknown and native pages retain the stock card.
- `kit_assets: ["base", "hold"]`: copy the shared kit/language/menu/tabs/card/icons
  assets and optionally the held-finger helper. Pages read assets from their own folder.
- `fonts: ["Cardo", "DepartureMono", "Emoji"]`: copy the named public OFL faces and
  their notices from `apps/kit/fonts/`. The emoji builder uses a standalone glyph list.

Write guards and reopen rekey hooks are mandatory relay contracts, available to every
app through `App.closing`, `App.closed` and `App.reopened`. They are never weakened by
manifest flags. Every admitted write has a process-owned `.writing` marker; keeper
activity follows it. Reopen settles outstanding writes before running hooks and publishing
a new key. An app registers its credential-lock semantics in those hooks, locally.
Loom’s generation guard and retirement acknowledgement remain its public-app contract.

## Machine configuration

`bin/kindle-config` reads `KINDLE_CONFIG` or the ignored local settings file (copy
`config/example.env`). Explicit environment values win. `KINDLE_HOST` is required;
`KINDLE_PORT` defaults to 2222; `KINDLE_HOST_KEY_ALIAS` defaults to the host.
`KINDLE_LOCK` can select a shared operator lease file; by default it is in the temporary
folder. Never stop another operator’s lease or service.

`KINDLE_DEVICE_CONFIG` optionally names a shell environment file to stage as
`config/device.env`. `device/enter.sh` exports it inside Alpine before launching a
command. Set `READER_MAC` and `NOTES_MAC` to your own SSH alias; their public defaults
are empty. This file can contain settings from an app side repository; it is never a
committed public asset. It is configuration, not a secret-transfer mechanism.

## Public cut

`tools/cut-public <public-target> <extra-target>` copies only tracked files in its
reviewed allowlist, never git history, into two new directories. No device is contacted.
It scans and tests the public target before succeeding. Publisher data, downloaded game
WADs, model weights, native build output, unattributed chess images and diagnostic UART
experiments are excluded. Chess uses letter pieces without image files. Source and build
recipes remain; common OFL fonts and notices are public assets.

The scanner checks names, addresses, home paths, device/sealed/provider tokens, private
key headers, generated relay key literals and publisher-text markers, case-insensitively.
It scans tracked files plus unignored additions, including decoded URL text and UTF-16
font strings; diagnostics print locations/rule IDs, never matched values. The reviewed
exceptions are the rule declarations themselves and three exact publisher attribution
lines in the Bible About page and its attribution test. These are notices, not Scripture;
changed lines lose their exception. No app, documentation folder or fixture is exempt.
