# App registration

## Adding an app

Put one JSON manifest at `apps/<id>/manifest.json`. This location also registers
native, external and Loom entries whose code lives elsewhere. JSON needs no
parser dependency on either the Mac or Alpine. Each installed manifest contributes
its identity to Home, controls and the shared kit; removing it removes that app
from those registries on regeneration.

For an invented offline Clock page:

```json
{
  "id": "clock",
  "name": "Clock",
  "entry": "Clock.sh",
  "kind": "web",
  "port": null,
  "shelf": { "name": "Work", "order": 0, "folder": false },
  "order": 7
}
```

Add the page and its Books wrapper, then run from the repository root:

```sh
python3 -B apps/generate_manifests.py
# Refresh kit copies using the copy loop at the start of bin/deploy, without deploying.
python3 -B apps/generate_manifests.py --check
```

Commit the manifest, generated files and kit copies together. The generator also
runs at the start of `bin/deploy`, before any device contact. Tests require the
committed output to match, so a fresh checkout works without deploying.

Required fields are `id`, `name`, `entry` and `kind`. `kind` is `web` for touch
pages opened/resumed through controls, `script` for runner entries, or `external`
for entries supplied outside this repository. `entry` is a library filename or an
absolute external script path. Web entries must be library filenames and also
require `port`: an integer for a helper or `null` for a static page. IDs are
letters, digits and underscores, beginning with a letter or underscore.

`shelf` is optional (Home itself has no shelf tile). Its `name`, numeric `order`
and boolean `folder` specify the category presentation. Apps on a shelf require a
numeric `order`. A nested folder uses `"folder": {"name": "Games", "order": 0}`;
then the app's `order` is its position inside that folder. Category and folder
positions must agree across their members; tile positions must be unique. Names
and order come from these fields, never from directory enumeration.

`library_name` overrides the Books wrapper's `# Name:` when it differs from the
shelf name (Mines is named Minesweeper in Books). Wrappers remain hand written;
`test_manifest.py` checks their names, web IDs and ports against the manifests.
Helper port constants are independently checked against manifests by `test_docs.py`.

The stdlib-only generator validates the entire installed set before writing:
duplicate IDs, entries, ports, occupied controls port 8382, missing required fields
and inconsistent presentation fail. Request IDs are exact matches against the
generated installed web entries; unknown IDs never become paths or shell source.

Generated and committed:

- `apps/home/static/apps.js`: ES5 `SHELVES` plus `APP_ENTRIES` for script dispatch.
- `device/home/apps.generated.sh`: POSIX `app_lookup` for both open and resume.
- `apps/kit/kit.js`: generated port configuration followed by `apps/kit/kit-source.js`.
  Edit the latter for kit behaviour, regenerate, then refresh the static copies.

The manifest deliberately covers only registration consumers. Static paths,
application descriptors, network flags, helper modules, assets and lifecycle
policies keep their existing owners. Private apps stay installed here for now;
this registration boundary does not yet package external connectors or change
helper retirement, activity leases or the deploy archive's contents.
