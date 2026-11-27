"""Verified streaming restore with private staging and atomic file replacement."""
import io
from pathlib import Path
import tarfile
import tempfile

from .backup import verify
from .transport import remote

COMMAND = r'''set -e
[ -d /mnt/us/klinux/device ] && grep -q ' /var/tmp/alpine ' /proc/mounts
umask 077
t=$(mktemp -d /mnt/us/klinux/.restore.XXXXXX)
part=
trap '[ -z "$part" ] || rm -f "$part"; rm -rf "$t"' EXIT
trap 'exit 1' HUP INT TERM
tar -xf - -C "$t"
(cd "$t/files" && sha256sum -c ../checksums >/dev/null)
while IFS= read -r name; do
  p=/$name
  d=${p%/*}
  a=$d
  while [ "$a" != / ]; do
    [ ! -L "$a" ] || exit 1
    a=${a%/*}; [ -n "$a" ] || a=/
  done
  [ ! -L "$p" ] || exit 1
  mkdir -p "$d"
  part=$p.restore.$$
  [ ! -e "$part" ] && [ ! -L "$part" ] || exit 1
  cp "$t/files/$name" "$part"
  chmod 600 "$part"
  mv "$part" "$p"
  part=
done < "$t/paths"
(cd / && sha256sum -c "$t/checksums" >/dev/null)
'''


def restore(dest):
    manifest, size = verify(dest)
    with tempfile.TemporaryFile() as archive:
        with tarfile.open(fileobj=archive, mode='w', format=tarfile.GNU_FORMAT) as bundle:
            for name in manifest['files']:
                bundle.add(Path(dest) / 'files' / name, arcname='files/' + name, recursive=False)
            for name, text in [
                ('paths', ''.join(n + '\n' for n in manifest['files'])),
                ('checksums', ''.join(h + '  ' + n + '\n' for n, h in manifest['files'].items())),
            ]:
                data = text.encode()
                member = tarfile.TarInfo(name)
                member.mode, member.size = 0o600, len(data)
                bundle.addfile(member, io.BytesIO(data))
        archive.seek(0)
        remote(COMMAND, source=archive)
    return manifest, size
