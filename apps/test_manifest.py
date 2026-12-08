"""Frozen pre-manifest identities: intentional behaviour changes must update this contract."""
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
# The manifest package is the same implementation used by the generator CLI.
from copy import deepcopy
from manifest import load, outputs, validate
from manifest.schema import unique_object

DISPATCH = {a['entry']: a['id'] for a in load(ROOT) if a['kind'] == 'web'}
PORTS = {a['id']: a['port'] for a in load(ROOT) if a.get('port')}

class ManifestContract(unittest.TestCase):
    def setUp(self):
        self.apps = load(ROOT)

    def test_generated_files_are_current(self):
        for name, content in outputs(self.apps, ROOT).items():
            with self.subTest(name=name):
                self.assertEqual((ROOT / name).read_text(), content)
        kit = (ROOT / 'apps/kit/kit.js').read_bytes()
        for folder in list((ROOT / 'apps').glob('*/static')) + [ROOT / 'loom/loomlib/web/static']:
            self.assertEqual((folder / 'kit.js').read_bytes(), kit, str(folder))

    def test_open_and_resume_match_old_values(self):
        for entry, ident in DISPATCH.items():
            result = self.lookup(self.apps, ident)
            self.assertEqual(result, [entry, str(PORTS[ident]) if ident in PORTS else ''])

    def lookup(self, apps, ident):
        shell = outputs(apps, ROOT)['device/home/apps.generated.sh']
        # Request text is a positional argument, never shell source.
        result = subprocess.run(['sh', '-c', shell + '\napp_lookup "$1" || exit 4\nprintf "%s\\n%s\\n" "$entry" "$port"', 'test', ident],
                                text=True, capture_output=True)
        return result.stdout.splitlines() if result.returncode == 0 else None

    def test_unknown_and_removed_request_ids_cannot_resolve(self):
        installed = [a for a in self.apps if a['id'] != 'reader']
        for ident in ['reader', 'missing', '../Reader', 'notes&other=1', 'notes; exit 0', 'Notes', '']:
            self.assertIsNone(self.lookup(installed, ident))
        self.assertEqual(self.lookup(installed, 'notes'), ['Notes.sh', '8381'])
        generated = outputs(installed, ROOT)
        self.assertNotIn('Reader.sh', generated['apps/home/static/apps.js'])
        self.assertNotIn('"8380"', generated['apps/kit/kit.js'].splitlines()[1])

    def test_wrappers_match_manifest_names_ids_and_ports(self):
        for app in self.apps:
            if app['kind'] == 'external':
                continue
            source = (ROOT / 'device/launcher' / app['entry']).read_text()
            self.assertIn('# Name: ' + app.get('library_name', app['name']) + '\n', source)
            if app['kind'] == 'web':
                match = re.search(r'webapp\.sh (\w+)(?: (\d+))?\s*>', source)
                self.assertIsNotNone(match, app['id'])
                self.assertEqual(match.groups(), (app['id'], str(app['port']) if app['port'] else None))

    def test_jobman_is_an_external_tile_after_bluetooth(self):
        app = next(a for a in self.apps if a['id'] == 'jobman')
        self.assertEqual(app['kind'], 'external')
        self.assertEqual(app['entry'], 'jobman.sh')
        from manifest.render import shelves
        work = next(s for s in shelves(self.apps) if s['name'] == 'Work')
        names = [t['name'] for t in work['tiles']]
        self.assertEqual(names[names.index('Bluetooth') + 1], 'Jobman')
        self.assertIsNone(self.lookup(self.apps, 'jobman'))
        self.assertFalse((ROOT / 'device/launcher/jobman.sh').exists())

    def test_validation_rejects_collisions(self):
        for field in ['id', 'entry', 'port']:
            with self.subTest(field=field):
                apps = deepcopy(self.apps)
                web = [a for a in apps if a['kind'] == 'web' and a['port']]
                web[0][field] = web[1][field]
                with self.assertRaises(ValueError):
                    validate(apps)
        apps = deepcopy(self.apps)
        next(a for a in apps if a['kind'] == 'web')['port'] = 8382
        with self.assertRaisesRegex(ValueError, 'occupied port'):
            validate(apps)

    def test_validation_rejects_missing_and_invalid_fields(self):
        example = next(a for a in self.apps if a['id'] == 'notes')
        for key in ['id', 'name', 'entry', 'kind', 'port', 'order']:
            app = deepcopy(example)
            del app[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate([app])
        for key, value in [('id', 'bad;id'), ('entry', '../Bad.sh'), ('port', True), ('port', 65536), ('port', '8381'), ('name', ''), ('shelf', {}), ('folder', {}), ('folder', None)]:
            app = dict(example, **{key: value})
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                validate([app])
        with self.assertRaisesRegex(ValueError, 'duplicate JSON field'):
            json.loads('{"id":"a","id":"b"}', object_pairs_hook=unique_object)

    def test_presentation_conflicts_are_rejected(self):
        apps = deepcopy(self.apps)
        shelf = next(a['shelf']['name'] for a in apps if sum(b.get('shelf', {}).get('name') == a.get('shelf', {}).get('name') for b in apps) > 1 and 'shelf' in a)
        work = [a for a in apps if a.get('shelf', {}).get('name') == shelf]
        work[0]['order'] = work[1]['order']
        with self.assertRaisesRegex(ValueError, 'tile order'):
            validate(apps)
        work[0]['order'] = 99
        work[0]['shelf']['folder'] = True
        with self.assertRaisesRegex(ValueError, 'inconsistent shelf'):
            validate(apps)

    def test_tailnet_capability_is_validated_and_defaults_off(self):
        app = dict(next(a for a in self.apps if a['id'] == 'reader'))
        for value in ('true', 1, None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'tailnet_on_open'):
                validate([dict(app, tailnet_on_open=value)])
        with self.assertRaisesRegex(ValueError, 'needs web app'):
            validate([dict(id='demo', name='Demo', entry='Demo.sh', kind='script', tailnet_on_open=True)])
        for enabled in (True, False):
            extension = dict(id='hosted_demo', name='Hosted demo', entry='HostedDemo.sh',
                             kind='web', port=None)
            if enabled:
                extension['tailnet_on_open'] = True
            shell = outputs(self.apps + [extension], ROOT)['device/home/apps.generated.sh']
            for ident, expected in [('hosted_demo', enabled), ('reader', True), ('loom', True),
                                    ('notes', False), ('unknown', False)]:
                result = subprocess.run(['sh', '-c', shell + '\napp_tailnet_on_open "$1"', 'test', ident])
                self.assertEqual(result.returncode, 0 if expected else 1, ident)

    def test_smart_tailnet_uses_installed_app_capabilities(self):
        extension = dict(id='hosted_demo', name='Hosted demo', entry='HostedDemo.sh',
                         kind='web', port=None, tailnet_on_open=True)
        registry = outputs(self.apps + [extension], ROOT)['device/home/apps.generated.sh']
        source = (ROOT / 'device/net/always.sh').read_text()
        policy = 'net_needed() {' + source.split('\nnet_needed() {', 1)[1].split('\n}\n', 1)[0] + '\n}'
        policy = policy.replace('lipc-get-prop', 'fake_lipc')
        stubs = '''
netstat() { printf '%s' "$ssh"; }
fake_lipc() { printf '%s' "$active"; }
cat() { printf '%s' "$hosted"; }
active=$1; hosted=$2; ssh=$3
'''
        for active, hosted, ssh, expected in [
                ('net.klinux.reader', '', '', True), ('net.klinux.loom', '', '', True),
                ('net.klinux.hosted_demo', '', '', True), ('net.klinux.notes', '', '', False),
                ('net.klinux.unknown', '', '', False),
                ('net.klinux.home', 'hosted_demo', '', True),
                ('net.klinux.home', 'notes', '', False),
                ('net.klinux.home', '', '', False),
                ('tech.hackerdude.shell_integration.launcher', 'hosted_demo', '', True),
                ('other', '', 'tcp 0 0 local:2222 remote ESTABLISHED', True),
                ('other', 'hosted_demo', '', False)]:
            with self.subTest(active=active, hosted=hosted, ssh=bool(ssh)):
                result = subprocess.run(['sh', '-c', registry + stubs + policy + '\nnet_needed',
                                         'test', active, hosted, ssh])
                self.assertEqual(result.returncode, 0 if expected else 1)
