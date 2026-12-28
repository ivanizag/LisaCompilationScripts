#!/usr/bin/env python3
"""The emulator steps that give the Office System diskettes the Desktop's
catalog:

  loscatalog.py ALERT.png LOS1.dc42 ... LOS5.dc42 > catalog.script

The Workshop's File Manager makes them without {!CATALOG}, {!CATALOG}$R and
{!SaveDesktop}, the files where the Desktop keeps what it shows of a disk:
they start the Lisa and install, but a running Desktop finds them "not in the
standard Lisa Office System format". Its Repair writes the catalog, as on
Apple's diskettes, and names the diskette with the generic Diskette, so it is
renamed after its volume, Office System 1 3.0...

ALERT.png is the screen with that alert, for its Repair button: the third
of its buttons, from the top, found by their sides (vertical black runs of
14 to 24 pixels in the right half of the alert), wherever the language puts
it. The steps insert each diskette, click Repair, rename it and eject it."""

import struct
import sys
import zlib

import dc42vol


def gray(fn):
    """the rows of an 8-bit grayscale PNG, as izlisa writes it"""
    d = open(fn, 'rb').read()
    pos, idat = 8, b''
    while pos < len(d):
        n, t = struct.unpack('>I4s', d[pos:pos + 8])
        c = d[pos + 8:pos + 8 + n]
        pos += 12 + n
        if t == b'IHDR':
            w, h, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', c)
            if depth != 8 or ctype != 0 or interlace:
                sys.exit('%s: not an 8-bit grayscale PNG' % fn)
        elif t == b'IDAT':
            idat += c
    raw = zlib.decompress(idat)
    rows, prev = [], bytearray(w)
    for y in range(h):
        f = raw[y * (w + 1)]
        line = bytearray(raw[y * (w + 1) + 1:(y + 1) * (w + 1)])
        for x in range(w):
            a = line[x - 1] if x else 0
            b = prev[x]
            c = prev[x - 1] if x else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else b if pb <= pc else c
                line[x] = (line[x] + pr) & 255
        rows.append(line)
        prev = line
    return rows


def buttons(rows):
    """the buttons of the alert, from the top: (left, top, right, bottom)"""
    w = len(rows[0])
    sides = {}
    for x in range(w // 2, w):
        y = 0
        while y < len(rows):
            if rows[y][x] < 128:
                y0 = y
                while y < len(rows) and rows[y][x] < 128:
                    y += 1
                if 14 <= y - y0 <= 24:
                    sides.setdefault((y0, y), []).append(x)
            y += 1
    out = []
    for (top, bottom), xs in sorted(sides.items()):
        # a button's two sides, wider than the icons below the alert
        if len(xs) < 2 or xs[-1] - xs[0] < 60:
            continue
        # the default button's thicker frame: one button
        if out and top < out[-1][3]:
            continue
        out.append((xs[0], top, xs[-1], bottom))
    return out


def volname(fn):
    v = dc42vol.DC42Volume(fn).mddf['volname']
    return v[1:1 + v[0]].decode('mac_roman')


def main():
    png, disks = sys.argv[1], sys.argv[2:]
    b = buttons(gray(png))
    if len(b) != 4:
        sys.exit('%s: %d buttons, not the 4 of the alert' % (png, len(b)))
    x0, y0, x1, y1 = b[2]
    repair = '%d,%d' % ((x0 + x1) // 2, (y0 + y1) // 2)
    steps = ['idle=1800,100000']
    for d in disks:
        name = volname(d)
        if any(not (c.isalnum() or c in ' .') for c in name):
            sys.exit('%s: the name %r can\'t be typed' % (d, name))
        steps += ['disk=%s' % d, '3000', 'idle=1800,30000',
                  'click=%s' % repair, 'idle=1800,100000',
                  'click=180,340', '600', 'type=%s' % name.replace(' ', '_'),
                  '600', 'click=400,200', 'idle=1800,30000',
                  'click=180,340', '300', 'key=Apple+E', '3000',
                  'idle=1800,30000']
    steps += ['power', 'idle=1800,100000']
    print(' '.join(steps))


main()
