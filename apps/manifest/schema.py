"""Validate installed manifests before any output is written (stdlib only)."""
import json
from pathlib import Path
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip()) and not any(ord(c) < 32 for c in value)


def order(value):
    return type(value) is int and value >= 0


def validate(apps, occupied_ports=(8382,)):
    ids, entries, ports = set(), set(), set(occupied_ports)
    categories, category_slots, folders, slots = {}, {}, {}, set()
    for app in apps:
        require(isinstance(app, dict), 'manifest must be an object')
        require(all(k in app for k in ('id', 'name', 'entry', 'kind')), 'missing required field')
        ident, entry = app['id'], app['entry']
        require(text(ident) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', ident), 'invalid ID')
        require(ident not in ids, 'duplicate ID: ' + ident)
        ids.add(ident)
        require(text(app['name']), 'missing name: ' + ident)
        require(text(entry) and (re.fullmatch(r'[A-Za-z0-9_-]+\.sh', entry) or
                re.fullmatch(r'/[A-Za-z0-9_/-]+\.sh', entry)) and '..' not in entry, 'invalid entry: ' + ident)
        entry_key = entry if entry.startswith('/') else '/mnt/us/documents/' + entry
        require(entry_key not in entries, 'duplicate entry: ' + entry)
        entries.add(entry_key)
        require(app['kind'] in ('web', 'script', 'external'), 'invalid launch kind: ' + ident)
        if 'library_name' in app:
            require(text(app['library_name']), 'invalid library name: ' + ident)
        if app['kind'] == 'web':
            require(not entry.startswith('/'), 'web entry must be a library filename')
            require('port' in app, 'missing port (use null for a static page): ' + ident)
        else:
            require('port' not in app, 'only web apps have ports: ' + ident)
        for field in ('retain_helper', 'activity_lease', 'kit_card', 'tailnet_on_open'):
            require(type(app.get(field, False)) is bool, 'invalid ' + field)
            require(not app.get(field) or app['kind'] == 'web', field + ' needs web app')
        for field, allowed in (('fonts', {'Cardo', 'DepartureMono', 'Emoji'}),
                               ('kit_assets', {'base', 'hold'})):
            values = app.get(field, [])
            require(isinstance(values, list) and all(isinstance(v, str) and v in allowed for v in values), 'invalid ' + field)
            require(len(values) == len(set(values)), 'duplicate ' + field)
        require(not app.get('retain_helper') or app.get('port') is not None, 'retention needs helper port')
        port = app.get('port')
        if port is not None:
            require(type(port) is int and 1 <= port <= 65535, 'invalid port: ' + ident)
            require(port not in ports, 'duplicate or occupied port: ' + str(port))
            ports.add(port)
        if 'shelf' not in app:
            require('order' not in app and 'folder' not in app, 'presentation needs a shelf')
            continue
        shelf = app['shelf']
        require(isinstance(shelf, dict) and text(shelf.get('name')) and order(shelf.get('order'))
                and type(shelf.get('folder')) is bool, 'missing shelf fields: ' + ident)
        require(order(app.get('order')), 'missing app order: ' + ident)
        name = shelf['name']
        require(name not in categories or categories[name] == shelf, 'inconsistent shelf: ' + name)
        require(shelf['order'] not in category_slots or category_slots[shelf['order']] == name, 'duplicate shelf order')
        categories[name], category_slots[shelf['order']] = shelf, name
        folder = app.get('folder')
        if 'folder' in app:
            require(isinstance(folder, dict) and text(folder.get('name')) and order(folder.get('order')), 'missing folder fields')
            key = (name, folder['name'])
            require(key not in folders or folders[key] == folder, 'inconsistent folder')
            folders[key] = folder
            slot = (name, folder['name'], app['order'])
        else:
            slot = (name, None, app['order'])
        require(slot not in slots, 'duplicate tile order')
        slots.add(slot)
    for (name, label), folder in folders.items():
        slot = (name, None, folder['order'])
        require(slot not in slots, 'folder overlaps a tile or folder')
        slots.add(slot)
    return apps


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON field: ' + key)
        result[key] = value
    return result


def load(root, extra_roots=()):
    roots = [Path(root)] + [Path(p).resolve() for p in extra_roots]
    require(len(set(p.resolve() for p in roots)) == len(roots), 'duplicate app root')
    for extra in roots[1:]:
        require(extra.is_dir() and any(extra.glob('apps/*/manifest.json')), 'extra root has no manifests: ' + str(extra))
    paths = [p for folder in roots for p in sorted(folder.glob('apps/*/manifest.json'))]
    apps = []
    for path in paths:
        app = json.loads(path.read_text(), object_pairs_hook=unique_object)
        require(app.get('id') == path.parent.name, 'manifest ID must match package directory')
        apps.append(app)
    return validate(apps)
