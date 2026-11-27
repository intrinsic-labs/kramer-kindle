"""Validate pinned archives without executing upstream installation scripts."""
import hashlib
import io
from pathlib import PurePosixPath
import tarfile
import urllib.request


def download(release):
    url = ('https://github.com/' + release['repo'] + '/releases/download/' +
           release['tag'] + '/' + release['asset'])
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read(128 * 1024 * 1024 + 1)
    if len(data) > 128 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != release['sha256']:
        raise ValueError('Release checksum mismatch')
    return data


def unpack(data):
    files = {}
    total = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:*') as archive:
        for member in archive:
            name = member.name[2:] if member.name.startswith('./') else member.name
            if name in ('', '.') and member.isdir():
                continue
            path = PurePosixPath(name)
            if (path.is_absolute() or '..' in path.parts or str(path) != name or
                    any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_./-+' for c in name)):
                raise ValueError('Unsafe release path')
            if member.isdir():
                continue
            if not member.isfile() or name in files:
                raise ValueError('Unsupported release member')
            total += member.size
            if total > 256 * 1024 * 1024:
                raise ValueError('Release too large')
            files[name] = (archive.extractfile(member).read(), member.mode & 0o777)
    return files


def bundle(files):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w', format=tarfile.GNU_FORMAT) as archive:
        for name, (data, mode) in sorted(files.items()):
            member = tarfile.TarInfo(name)
            member.size, member.mode = len(data), mode
            archive.addfile(member, io.BytesIO(data))
    return stream.getvalue()
