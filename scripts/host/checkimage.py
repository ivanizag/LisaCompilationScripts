"""Checks that an emulator stage did its job, so make keeps no checkpoint
from a run that stopped early:

    python3 scripts/host/checkimage.py IMAGE [--min N] [--new BEFORE N] [NAME ...]

IMAGE is a ProFile image or a DC42 diskette. It fails unless the volume
holds every NAME (case ignored), at least N files with --min, and with
--new at least N files that BEFORE doesn't hold or holds with other
contents. Prints the file count.
"""
import argparse
import sys

import lisavol
from dc42vol import DC42Volume, files


def open_volume(fn):
    if fn.lower().endswith('.dc42'):
        return DC42Volume(fn)
    return lisavol.Volume(fn)


def contents(fn):
    vol = open_volume(fn)
    out = {}
    for r in files(vol):
        try:
            data = vol.read_file(r['sfile'])
        except Exception:  # ScrapOne and ScrapTwo don't read on any image
            data = None
        out[r['name'].upper()] = data
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image')
    ap.add_argument('names', nargs='*')
    ap.add_argument('--min', type=int, default=0)
    ap.add_argument('--new', nargs=2, metavar=('BEFORE', 'N'))
    a = ap.parse_intermixed_args()
    have = contents(a.image) if a.new else \
        {r['name'].upper(): None for r in files(open_volume(a.image))}
    bad = ['missing %s' % n for n in a.names if n.upper() not in have]
    if len(have) < a.min:
        bad.append('%d files, expected at least %d' % (len(have), a.min))
    if a.new:
        before = contents(a.new[0])
        new = sum(1 for n, d in have.items()
                  if n not in before or (d is not None and before[n] != d))
        if new < int(a.new[1]):
            bad.append('%d new or changed files, expected at least %s'
                       % (new, a.new[1]))
        print('%s: %d files, %d new or changed' % (a.image, len(have), new))
    else:
        print('%s: %d files' % (a.image, len(have)))
    for b in bad:
        print('%s: %s' % (a.image, b), file=sys.stderr)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
