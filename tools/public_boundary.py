"""Release text boundary. Diagnostics identify locations, never matched values."""
from pathlib import Path
import re
import os
import ast
import hashlib
import subprocess
from urllib.parse import unquote

# Only generic rules belong here; installation-specific terms stay outside the repo.
RULES = {
    'home-path': r'/users/',
    'tailnet-host': r'\bts\.net\b',
    'private-ip': r'\b(?:100|10|192\.168)\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b|\b172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b',
    'device-token': r'dev\.[a-z0-9][a-z0-9-]{0,31}\.[a-z0-9_-]{43}(?![a-z0-9_-])',
    'sealed-token': r'"box"\s*:\s*"[a-z0-9_-]{40,}"',
    'relay-key': r'\bRELAY_KEY\s*=\s*[\x22\x27][a-z0-9_-]{24}[\x22\x27]',
    'provider-key': r'\b(?:sk-(?:or-v1-)?[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9]{30,})',
    'private-key': r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    'bible-text': r'In the beginning,? God created the heavens|English Standard Version|Crossway Bibles|all rights reserved.*ESV',
}
# Exact publisher attribution lines, not Scripture. Changing them requires review.
NOTICE_EXCEPTIONS = {('apps/bible/static/index.html', 'a049eda22c6ea4d77c9fa8372e2e15b310001fb87f0c95896ca6cc3d45f42a4d', 'bible-text'), ('apps/bible/tests/test_page.py', '4cf5a6a8218c189dbf75fa1f520764e3b3a277f126847bc30bc1944afdd809be', 'bible-text'), ('apps/bible/static/index.html', 'e4488df37dd6b82d16d3b4f3df9a78ee5228d6b3626e07ca47c529f40fc2fd7e', 'bible-text')}
EXCLUDED_DIRS = {'.git', '__pycache__', 'node_modules', '.venv', 'dist', 'bible-out'}


def files(root):
    """Tracked and unignored additions in a checkout; all delivered files in a seed."""
    root = Path(root)
    if (root / '.git').exists():
        names = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z', '--cached', '--others', '--exclude-standard']).decode().split('\0')
        return sorted({root / n for n in names if n and (root / n).is_file()})
    return sorted(p for p in root.rglob('*') if p.is_file() and not any(c in EXCLUDED_DIRS for c in p.relative_to(root).parts))


def patterns():
    """Load optional private regexes at scan time, without exposing their values."""
    found = {name: re.compile(value, re.I) for name, value in RULES.items()}
    source = os.environ.get('KINDLE_PRIVATE_TERMS')
    if source:
        try:
            lines = Path(source).read_text().splitlines()
        except (OSError, UnicodeError):
            raise ValueError('Cannot read KINDLE_PRIVATE_TERMS file') from None
        extra = []
        for number, line in enumerate(lines, 1):
            term = line.split('#', 1)[0].strip()
            if not term:
                continue
            try:
                extra.append(re.compile(term, re.I))
            except re.error:
                raise ValueError('Invalid private regex at line %d' % number) from None
        found['private-name'] = extra
    return found


def scan_content(name, body, active):
    """Check one named blob; the same rules apply to trees and commit messages."""
    hits = []
    texts = [body.decode('utf-8', errors='replace')]
    if b'\0' in body:
        texts += [body.decode(encoding, errors='replace') for encoding in ('utf-16-be', 'utf-16-le')]
    for text in texts:
        for number, line in enumerate((name + '\n' + unquote(text)).splitlines()):
            # Generic declarations may describe their own forbidden shapes.
            declaration = False
            if name == 'tools/public_boundary.py' and line.startswith('    \x27'):
                try:
                    definition = ast.literal_eval('{' + line + '}')
                except (ValueError, SyntaxError):
                    definition = {}
                if len(definition) == 1 and all(RULES.get(k) == v for k, v in definition.items()):
                    declaration = True
            for rule, pattern in active.items():
                if declaration and rule in RULES:
                    continue
                matches = any(p.search(line) for p in pattern) if isinstance(pattern, list) else pattern.search(line)
                if matches and (name, hashlib.sha256(line.encode()).hexdigest(), rule) not in NOTICE_EXCEPTIONS:
                    hits.append((name, number, rule))
    return sorted(set(hits))


def scan(root):
    root = Path(root)
    active = patterns()
    return sorted(set(hit for path in files(root)
                      if path.relative_to(root).parts[0] != 'private'
                      for hit in scan_content(path.relative_to(root).as_posix(),
                                              path.read_bytes(), active)))
