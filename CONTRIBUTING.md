# Contributing

Clone the repository and use Python 3.9 or newer and Node.js 22. Core tests
need no Kindle, accounts or downloaded content. From the repository root,
prepare the shared page assets:

```sh
python3 -B apps/generate_manifests.py
python3 -B -c 'import sys; from pathlib import Path; sys.path.insert(0,"apps"); from manifest import load; from manifest.assets import copy_assets; copy_assets(Path("."), load(Path(".")))'
```

Follow [VERIFY.md](VERIFY.md) for the exact CI commands, browser/emulator checks,
no-device staging and authorized device verification. Create an app without
editing the platform using the [worked example](docs/extra-apps.md#worked-example-a-static-app).

## Branches and releases

Open pull requests from short-lived topic branches into dev. Work lands on dev
through pull requests. main holds tagged releases only: releases merge dev into
main and are tagged vX.Y.Z using Semantic Versioning. Release candidates are tags
such as v1.0.0-rc.1, not a separate branch.

## Changes

Device pages must use ES5 compatible with WebKit 534: no flexbox, fetch,
promises, let/const, arrow functions or touch events. Use paged layouts and
avoid animation. Keep files small, with one concern each. Follow the
[design language](design/language.md) and update the owning docs with changes.

Never commit licensed content such as Bible text, WADs, Kindle fonts, firmware
or prebuilt FBInk binaries. Keep credentials, generated page keys and personal
data out of commits. Use invented test data and preserve third-party notices.

The public scanner checks generic secret and content patterns. To add local
private terms, set KINDLE_PRIVATE_TERMS to a file outside the checkout containing
one case-insensitive regex per line; # starts a comment. Unset means generic
checks only. Run both tools/scan-public and tools/scan-public --history; the latter
requires a full clone and checks every HEAD ancestor tree and message. Diagnostics identify file, line and rule without echoing matches.
Keep that file private and choose regex boundaries to avoid unrelated words.
