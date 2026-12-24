"""LisaGuide's demonstrations in another language.

LisaGuide's demonstrations ({T7}Sim*.jrnl) are journals of the window
manager (LIBWM-EVENTS: StartPlayback, ReadJournal, GetOp): Apple's mouse
and keyboard, recorded on the English Desktop. In a translation the menu
titles and the documents' texts move, and the names typed change, so the
demonstrations click and type in the wrong places. This rewrites them from
a list of changes, demos.txt in the language's GUIDE_APIM folder:

  menus FILE EDIT TOPICS   how far to move, in pixels, the presses in the
                           menu bar on each of the English titles, and the
                           menus they pull down
  SimCut 546,56 +16,+0     move the presses and releases of the button at
                           that point; the pointer moves on its way there
  SimRen My Memo = Mi nota type this in place of what Apple typed

A journal without changes is copied as it is, byte for byte.

The journal's ops (GetOp, WhatKind): 2 no key, 3 a key event (KeyEvent,
LIBHW-HWINT: key, ascii, state, mouseX, mouseY, time; then keyStatus), 4
and 5 the button the same or changed, 6 the mouse the same, 7 the mouse at
an absolute point, 128-191 and 192-255 the mouse moved, 8-10 and 64-95
time, 11 the beginning, 12 the end, 13, 14 and 96-127 runs of an op, 15
and 16 the key map changed or the same, 20-33 groups of two ops.
"""
import re
import struct

# the groups of two ops (LIBWM-EVENTS: expandSet, opA, opB)
GROUP = {20: (6, 2), 21: (20, 6), 32: (20, 64), 33: (20, 65), 22: (21, 2),
         23: (21, 4), 24: (21, 64), 25: (21, 65), 26: (21, 69),
         27: (21, 70), 28: (20, 70), 29: (28, 6), 30: (2, 6), 31: (30, 4)}
# the Lisa's key codes of letters and the space
KEYS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ ",
                [0x70, 0x6e, 0x6d, 0x7b, 0x60, 0x69, 0x6a, 0x6b, 0x53, 0x54,
                 0x55, 0x59, 0x58, 0x6f, 0x5f, 0x44, 0x75, 0x65, 0x76, 0x66,
                 0x52, 0x6c, 0x77, 0x7a, 0x67, 0x79, 0x5c]))
BUTTON = 6
KEYEVENT = ">BBhhhi"


def kind(op):
    if op in (2, 3):
        return "key"
    if op in (4, 5):
        return "btn"
    if op in (6, 7) or op >= 128:
        return "mouse"
    if op in (8, 9, 10) or 64 <= op < 96:
        return "time"
    if op == 11:
        return "begin"
    if op == 12:
        return "end"
    if op in (13, 14) or 96 <= op < 128:
        return "run"
    if op in (15, 16):
        return "map"
    if op in GROUP:
        return "group"
    raise ValueError("op %d" % op)


def decode(b):
    """The journal's events, (kind, op, data), the mouse's as absolute
    points; and the bytes after its end."""
    p = 0

    def rd(n):
        nonlocal p
        p += n
        return b[p - n:p]
    pending = []
    run = [0, 0]

    def getop():
        if pending:
            return pending.pop()
        if run[0] == 0:
            op = rd(1)[0]
            if kind(op) == "run":
                if op == 13:
                    run[0] = rd(1)[0]
                elif op == 14:
                    run[0] = struct.unpack(">i", rd(4))[0]
                else:
                    run[0] = op - 96
                run[1] = rd(1)[0]
        if run[0] > 0:
            op = run[1]
            run[0] -= 1
        while op in GROUP:
            op, second = GROUP[op]
            pending.append(second)
        return op
    ev = []
    h = v = 0
    while True:
        op = getop()
        k = kind(op)
        if k == "begin":
            t, v, h, w = struct.unpack(">ihhh", rd(10))
            ev.append([k, op, (t, h, v, w, rd(16))])
        elif k == "end":
            ev.append([k, op, None])
            return ev, b[p:]
        elif k == "key":
            ev.append([k, op, rd(14) if op == 3 else None])
        elif k == "mouse":
            if op == 7:
                v, h = struct.unpack(">hh", rd(4))
            elif op >= 192:
                h += (op & 7) - 4
                v += (op - 192) // 8 - 4
            elif op >= 128:
                h += rd(1)[0] - 128
                v += op - 160
            ev.append([k, op, (h, v)])
        elif k == "time":
            n = {8: 1, 9: 2, 10: 4}.get(op, 0)
            ev.append([k, op, rd(n)])
        elif k == "map":
            ev.append([k, op, rd(16) if op == 15 else None])
        else:
            ev.append([k, op, None])


def encode(ev, tail):
    """The journal of the events, its ops in groups and runs."""
    units = []
    h = v = 0
    for k, op, d in ev:
        if k == "begin":
            t, h, v, w, keys = d
            units.append(bytes([op]) + struct.pack(">ihhh", t, v, h, w) + keys)
        elif k == "mouse":
            nh, nv = d
            dh, dv = nh - h, nv - v
            if dh == dv == 0:
                units.append(bytes([6]))
            elif -4 <= dh <= 3 and -4 <= dv <= 3:
                units.append(bytes([192 + (dv + 4) * 8 + dh + 4]))
            elif -128 <= dh <= 127 and -32 <= dv <= 31:
                units.append(bytes([160 + dv, dh + 128]))
            else:
                units.append(bytes([7]) + struct.pack(">hh", nv, nh))
            h, v = nh, nv
        else:
            units.append(bytes([op]) + (d or b""))
    # groups of ops in one, the longest first
    flat = {}

    def expand(op):
        if op not in GROUP:
            return [op]
        a, b = GROUP[op]
        return expand(a) + expand(b)
    for g in GROUP:
        flat[g] = bytes(expand(g))
    grouped = []
    i = 0
    while i < len(units):
        for g, seq in sorted(flat.items(), key=lambda x: -len(x[1])):
            if b"".join(units[i:i + len(seq)]) == seq and \
                    all(len(u) == 1 for u in units[i:i + len(seq)]):
                grouped.append(bytes([g]))
                i += len(seq)
                break
        else:
            grouped.append(units[i])
            i += 1
    units = grouped
    out = bytearray()
    i = 0
    while i < len(units):
        u = units[i]
        n = 1
        while len(u) == 1 and i + n < len(units) and units[i + n] == u:
            n += 1
        if n == 1:
            out += u
        elif n < 32:
            out += bytes([96 + n]) + u
        elif n < 256:
            out += bytes([13, n]) + u
        else:
            out += bytes([14]) + struct.pack(">i", n) + u
        i += n
    return bytes(out) + tail


def keyevent(d):
    return list(struct.unpack(KEYEVENT, d[:12])) + [d[12:]]


def pack_key(k):
    return struct.pack(KEYEVENT, *k[:6]) + k[6]


def typed(ev):
    """The indexes of the key events that type letters or spaces."""
    return [i for i, (k, op, d) in enumerate(ev) if k == "key" and op == 3
            and keyevent(d)[1] in range(32, 127)]


def retype(ev, old, new):
    keys = typed(ev)
    text = "".join(chr(keyevent(ev[i][2])[1]) for i in keys)
    at = text.find(old)
    if at < 0 or text.find(old, at + 1) >= 0:
        raise SystemExit("typed %r: no single %r" % (text, old))
    keys = keys[at:at + len(old)]
    if len(new) < len(old):
        raise SystemExit("%r is shorter than %r" % (new, old))
    # the letters to add are typed as the last one, after the same pause
    # as between the last two
    first, last = keys[-2] if len(keys) > 1 else keys[-1], keys[-1]
    gap = [list(e) for e in ev[first:last]]
    for _ in range(len(new) - len(old)):
        ev[last:last] = [list(e) for e in gap]
    for i, c in zip(typed(ev)[typed(ev).index(keys[0]):], new):
        k = keyevent(ev[i][2])
        k[0], k[1], k[2] = KEYS[c.upper()], ord(c), \
            (k[2] & ~2) | (2 if c.isupper() else 0)
        ev[i][2] = pack_key(k)


def move(ev, moves, menus):
    """Moves the presses and releases of the button, and the mouse with
    them: between two of them, from where the first moved to where the
    second did."""
    anchors = []
    used = set()
    menu = None
    for i, (k, op, d) in enumerate(ev):
        if k == "key" and op == 3 and keyevent(d)[0] == BUTTON:
            key = keyevent(d)
            down = key[1] == 0
            at = (key[3], key[4])
            if down:
                menu = None
                if at[1] <= 12 and menus:
                    menu = menus[0 if at[0] < 98 else 1 if at[0] < 151 else 2]
            dh, dv = moves.get(at, (menu or 0, 0))
            used.add(at)
            anchors.append((i, dh, dv))
            if not down:
                menu = None
    if set(moves) - used:
        raise SystemExit("no press or release at %s" %
                         sorted(set(moves) - used))
    marks = [(0, 0, 0)] + anchors
    for (i0, h0, v0), (i1, h1, v1) in zip(marks, marks[1:] + [(len(ev),) +
                                                             marks[-1][1:]]):
        for i in range(i0, i1 + (i1 < len(ev))):
            k, op, d = ev[i]
            f = (i - i0) / max(i1 - i0, 1)
            dh, dv = round(h0 + (h1 - h0) * f), round(v0 + (v1 - v0) * f)
            if k == "mouse":
                ev[i][2] = (d[0] + dh, d[1] + dv)
            elif k == "key" and op == 3 and i == i1:
                key = keyevent(d)
                key[3] += dh
                key[4] += dv
                ev[i][2] = pack_key(key)


def read_changes(path):
    """{journal: (moves, types)} and the menus' moves of demos.txt."""
    changes = {}
    menus = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip() or line.startswith(";"):
                continue
            if line.startswith("menus "):
                menus = [int(n) for n in line.split()[1:]]
                continue
            name, rest = line.split(" ", 1)
            moves, types = changes.setdefault(name.upper(), ({}, []))
            m = re.fullmatch(r"(\d+),(\d+) ([+-]\d+),([+-]\d+)", rest)
            if m:
                h, v, dh, dv = map(int, m.groups())
                moves[(h, v)] = (dh, dv)
            else:
                old, new = rest.split(" = ")
                types.append((old, new))
    return changes, menus


def translate(name, data, changes, menus):
    """The journal for the language."""
    moves, types = changes.get(name.upper().split(".")[0], ({}, []))
    ev, tail = decode(data)
    before = [list(e) for e in ev]
    for old, new in types:
        retype(ev, old, new)
    move(ev, moves, menus)
    if ev == before:
        return data
    return encode(ev, tail)
