# Contributing

Clone the repository and use Python 3.9 or newer and Node.js 22. Core tests
need no Kindle, accounts or downloaded content. From the repository root,
prepare the shared page assets:

```sh
python3 -B apps/generate_manifests.py
python3 -B -c 'import sys; from pathlib import Path; sys.path.insert(0,"apps"); from manifest import load; from manifest.assets import copy_assets; copy_assets(Path("."), load(Path(".")))'
```

Run the same checks as [.github/workflows/ci.yml](.github/workflows/ci.yml):

```sh
failed=""
for t in apps/*/tests/*.test.js; do
  echo "::group::$t"
  node "$t" || failed="$failed $t"
  echo "::endgroup::"
done
[ -z "$failed" ] || { echo "Failed:$failed"; exit 1; }
(cd apps && python3 -B -m unittest discover -s . -t . -p 'test_*.py')
(cd loom && python3 -B -m unittest discover -s tests)
python3 -B tools/scan-public
if [ -f private/run-tests ]; then python3 -B private/run-tests; fi
```

Browser suites skip when Playwright or Chromium is absent, as on hosted CI.
See [testing](docs/testing.md) for browser setup and focused checks. Device
access and deployment are separate from these tests.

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
checks only. Diagnostics identify file, line and rule without echoing matches.
Keep that file private and choose regex boundaries to avoid unrelated words.
