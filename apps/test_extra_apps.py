"""Public extension contract, using an invented retained-writer app."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from manifest import load, outputs
from manifest.staging import stage

ROOT = Path(__file__).resolve().parents[1]


class ExtraApps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.extra = Path(self.tmp.name) / 'extension'
        app = self.extra / 'apps/writer'
        (app / 'static').mkdir(parents=True)
        (app / 'static/index.html').write_text('<p>Invented writer</p>')
        self.app = dict(id='writer', name='Writer', entry='Writer.sh', kind='web', port=8391,
                        retain_helper=True, activity_lease=True, kit_card=True,
                        kit_assets=['base'], fonts=['Cardo'])
        self.manifest = app / 'manifest.json'
        self.save()
        wrapper = self.extra / 'device/launcher/Writer.sh'
        wrapper.parent.mkdir(parents=True)
        wrapper.write_text('#!/bin/sh\n# Name: Writer\nsh /mnt/us/klinux/device/launcher/webapp.sh writer 8391\n')

    def save(self):
        self.manifest.write_text(json.dumps(self.app))

    def test_merged_registries_and_assets_only_change_staging(self):
        before = {name: (ROOT / name).read_bytes() for name in outputs(load(ROOT), ROOT)}
        target = Path(self.tmp.name) / 'runtime'
        with patch.dict(os.environ, {}, clear=True):
            stage(ROOT, target, [self.extra])
        self.assertIn('Writer.sh', (target / 'apps/home/static/apps.js').read_text())
        self.assertIn('"8391": "writer"', (target / 'apps/kit/kit.js').read_text())
        for name in ['kit.js', 'kit-card.js', 'Cardo-Regular.ttf', 'LICENSE-Cardo']:
            self.assertTrue((target / 'apps/writer/static' / name).is_file(), name)
        self.assertTrue((target / 'device/launcher/Writer.sh').is_file())
        # Deploy copies only staged device/launcher wrappers into documents.
        # An external tile must never supply Jobman's independently owned entry.
        self.assertFalse((target / 'device/launcher/jobman.sh').exists())
        self.assertFalse((target / 'device/launcher/BTManager.sh').exists())
        self.assertEqual(list(target.rglob('jobman.sh')), [])
        self.assertIn('jobman.sh', (target / 'apps/home/static/apps.js').read_text())
        for field in ['retain_helper', 'activity_lease', 'kit_card']:
            script = '. "$1"; app_' + field + ' writer; app_' + field + ' missing && exit 7; exit 0'
            subprocess.run(['sh', '-c', script, 'sh', str(target / 'device/home/apps.generated.sh')], check=True)
        for name, value in before.items():
            self.assertEqual((ROOT / name).read_bytes(), value)

    def test_core_and_extra_collisions_fail_before_target_created(self):
        original = deepcopy(self.app)
        for key, value in [('id', 'notes'), ('entry', 'Notes.sh'), ('port', 8381), ('port', 8382)]:
            self.app = dict(original, **{key: value})
            self.save()
            target = Path(self.tmp.name) / 'never-created'
            with self.assertRaises(ValueError):
                stage(ROOT, target, [self.extra])
            self.assertFalse(target.exists())

    def test_multiple_extra_roots_share_validation(self):
        second = Path(self.tmp.name) / 'second'
        app = second / 'apps/other'
        app.mkdir(parents=True)
        data = dict(self.app, id='other', entry='Other.sh')
        (app / 'manifest.json').write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'port'):
            load(ROOT, [self.extra, second])
        with self.assertRaisesRegex(ValueError, 'duplicate app root'):
            load(ROOT, [self.extra, self.extra])
        with self.assertRaisesRegex(ValueError, 'no manifests'):
            load(ROOT, [second / 'absent'])

    def test_check_ignores_local_extensions_and_cli_refuses_tree_output(self):
        env = dict(os.environ, KINDLE_EXTRA_APPS=str(self.extra))
        subprocess.run(['python3', '-B', str(ROOT / 'apps/generate_manifests.py'), '--check'], env=env, check=True)
        result = subprocess.run(['python3', '-B', str(ROOT / 'apps/generate_manifests.py')], env=env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)

    def test_explicit_device_config_enters_staging_only(self):
        config = Path(self.tmp.name) / 'device.env'
        config.write_text('READER_MAC=sample-host\n')
        target = Path(self.tmp.name) / 'configured'
        with patch.dict(os.environ, {'KINDLE_DEVICE_CONFIG': str(config)}):
            stage(ROOT, target, [self.extra])
        self.assertEqual((target / 'config/device.env').read_bytes(), config.read_bytes())

    def test_missing_wrapper_is_generated_for_a_web_extension(self):
        (self.extra / 'device/launcher/Writer.sh').unlink()
        target = Path(self.tmp.name) / 'with-wrapper'
        stage(ROOT, target, [self.extra])
        self.assertIn('webapp.sh writer 8391', (target / 'device/launcher/Writer.sh').read_text())

    def test_leftover_ignored_files_in_the_checkout_do_not_block_staging(self):
        # A checkout from before an app moved out keeps its ignored files (key.js, kit copies).
        import shutil
        core = Path(self.tmp.name) / 'core'
        shutil.copytree(ROOT, core, ignore=shutil.ignore_patterns('.git', 'private', '__pycache__', 'node_modules'))
        (core / 'apps/writer/static').mkdir(parents=True)
        (core / 'apps/writer/static/stale.js').write_text('old')
        target = Path(self.tmp.name) / 'runtime'
        with patch.dict(os.environ, {}, clear=True):
            stage(core, target, [self.extra])
        self.assertTrue((target / 'apps/writer/static/index.html').is_file())
        self.assertFalse((target / 'apps/writer/static/stale.js').exists())

    def test_deploy_refuses_to_orphan_a_running_extra_helper(self):
        text = (ROOT / 'bin/deploy').read_text()
        self.assertIn('KNOWN=', text)
        self.assertIn('is not in this deploy', text)
