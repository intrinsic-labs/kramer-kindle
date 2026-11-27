"""Build an isolated runtime tree. No device commands and no writes to the checkout."""
from pathlib import Path
import shutil

from .schema import load
from .render import outputs
from .assets import copy_assets

EXCLUDED = ('__pycache__', 'tests', '*_test', '*_test.*', 'test_*.py',
            'key.js', 'key.js.part', 'build.js', 'build.js.part', 'kept-*.js')


def stage(root, target, extras=()):
    root, target = Path(root).resolve(), Path(target).resolve()
    if target.exists():
        raise ValueError('staging target must not exist')
    if target == root or target in root.parents or root in target.parents:
        raise ValueError('staging target must be outside checkout')
    apps = load(root, extras)  # validate everything before copying anything
    ignore = shutil.ignore_patterns(*EXCLUDED)
    target.mkdir(parents=True)
    for name in ('device', 'rootfs', 'loom', 'apps'):
        shutil.copytree(root / name, target / name, ignore=ignore)
    for extra in extras:
        extra = Path(extra).resolve()
        for manifest in sorted(extra.glob('apps/*/manifest.json')):
            app = manifest.parent
            destination = target / 'apps' / app.name
            if destination.exists():
                if (root / 'apps' / app.name / 'manifest.json').exists():
                    raise ValueError('extra app collides with a core app: ' + app.name)
                # Ignored files left in the checkout from before the app moved out (key.js, kit copies).
                shutil.rmtree(destination)
            shutil.copytree(app, destination, ignore=ignore)
        # Wrappers are optional, but only declared entries may enter the bundle.
        for app in load(extra):
            if app['kind'] == 'external':
                continue
            wrapper = extra / 'device/launcher' / app['entry']
            if not wrapper.is_file() and app['kind'] == 'web':
                wrapper_target = target / 'device/launcher' / app['entry']
                if wrapper_target.exists():
                    raise ValueError('extra wrapper collides: ' + app['entry'])
                wrapper_target.write_text('#!/bin/sh\n# Name: ' + app.get('library_name', app['name']) + '\nsetsid sh /mnt/us/klinux/device/launcher/webapp.sh ' + app['id'] + ' ' + str(app.get('port') or '') + ' >/tmp/klinux-' + app['id'] + '-launch.log 2>&1 </dev/null &\n')
            elif not wrapper.is_file():
                raise ValueError('script entry needs wrapper: ' + app['id'])
            if wrapper.is_file():
                destination = target / 'device/launcher' / app['entry']
                if destination.exists():
                    raise ValueError('extra wrapper collides: ' + app['entry'])
                shutil.copy2(wrapper, destination)
    for name, content in outputs(apps, root).items():
        (target / name).write_text(content)
    copy_assets(target, apps)
    import os
    config = os.environ.get('KINDLE_DEVICE_CONFIG')
    if config:
        (target / 'config').mkdir()
        shutil.copy2(config, target / 'config/device.env')
    return apps
