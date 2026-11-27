"""Copy only declared public assets into each page (also used by deploy staging)."""
from pathlib import Path
import shutil

FONT_FILES = {
    'Cardo': ['Cardo-Regular.ttf', 'Cardo-Bold.ttf', 'Cardo-Italic.ttf', 'LICENSE-Cardo'],
    'DepartureMono': ['DepartureMono-Regular.ttf', 'LICENSE-DepartureMono'],
    'Emoji': ['Emoji.ttf', 'LICENSE-NotoEmoji.txt'],
}


def copy_assets(root, apps):
    root = Path(root)
    kit = root / 'apps/kit'
    for app in apps:
        if app['kind'] != 'web':
            continue
        page = root / ('loom/loomlib/web/static' if app['id'] == 'loom' else 'apps/' + app['id'] + '/static')
        if not page.is_dir():
            raise ValueError('missing page directory: ' + app['id'])
        for asset in app.get('kit_assets', []):
            if asset == 'base':
                for name in ['kit.js', 'kit.css', 'lang.css']:
                    shutil.copy2(kit / name, page / name)
                for name in ['menu', 'icons', 'prefs', 'pages', 'tabs', 'card']:
                    shutil.copy2(kit / (name + '.js'), page / ('kit-' + name + '.js'))
                shutil.copy2(kit / 'card.css', page / 'kit-card.css')
                shutil.copytree(kit / 'icons', page / 'icons', dirs_exist_ok=True)
            elif asset == 'hold':
                shutil.copy2(kit / 'hold.js', page / 'hold.js')
        for family in app.get('fonts', []):
            for name in FONT_FILES[family]:
                shutil.copy2(kit / 'fonts' / name, page / name)
    # Home has no launch manifest: it is the platform shell.
    home = root / 'apps/home/static'
    for name in ['kit.js', 'kit.css', 'lang.css']:
        shutil.copy2(kit / name, home / name)
    for name in ['menu', 'icons', 'prefs', 'pages', 'tabs', 'card']:
        shutil.copy2(kit / (name + '.js'), home / ('kit-' + name + '.js'))
    shutil.copy2(kit / 'card.css', home / 'kit-card.css')
    shutil.copytree(kit / 'icons', home / 'icons', dirs_exist_ok=True)
    shutil.copy2(root / 'apps/relay/panel.py', root / 'loom/loomlib/panel.py')
