"""Scan every HEAD ancestor's full tree and message (or only those after `since`), without checking files out."""
import subprocess

from public_boundary import patterns, scan_content


def git(root, *args):
    try:
        return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        raise ValueError('Cannot read complete Git history') from None


def scan_history(root, since=None):
    if git(root, 'rev-parse', '--is-shallow-repository').strip() != b'false':
        raise ValueError('History scan requires a full clone (fetch-depth: 0)')
    active = patterns()
    commits = git(root, 'rev-list', since + '..HEAD' if since else 'HEAD').decode('ascii').splitlines()
    cached, hits = {}, []
    # Batch requests keep large histories from starting one process per blob.
    with subprocess.Popen(['git', '-C', str(root), 'cat-file', '--batch'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as reader:
        try:
            for commit in commits:
                message = git(root, 'cat-file', 'commit', commit).split(b'\n\n', 1)[1]
                for name, line, rule in scan_content('COMMIT_MESSAGE', message, active):
                    hits.append((commit + ':' + name, line, rule))
                tree = git(root, 'ls-tree', '-rz', '--full-tree', commit)
                for record in tree.split(b'\0'):
                    if not record:
                        continue
                    metadata, raw_name = record.split(b'\t', 1)
                    mode, kind, oid = metadata.split()
                    name = raw_name.decode('utf-8', errors='replace')
                    if kind != b'blob':
                        # A submodule's tree is not present in the containing repo.
                        hits.append((commit + ':' + name, 0, 'unscanned-gitlink'))
                        continue
                    key = (name, oid)
                    if key not in cached:
                        reader.stdin.write(oid + b'\n')
                        reader.stdin.flush()
                        header = reader.stdout.readline().split()
                        if len(header) != 3 or header[1] != b'blob':
                            raise ValueError('Cannot read history blob')
                        size = int(header[2])
                        body = reader.stdout.read(size)
                        if len(body) != size or reader.stdout.read(1) != b'\n':
                            raise ValueError('Incomplete history blob')
                        cached[key] = scan_content(name, body, active)
                    hits.extend((commit + ':' + path, line, rule)
                                for path, line, rule in cached[key])
        finally:
            reader.stdin.close()
            reader.wait()
    if reader.returncode:
        raise ValueError('Cannot read history blobs')
    return sorted(set(hits))
