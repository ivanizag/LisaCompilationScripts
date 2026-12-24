"""
lisaguide: LisaGuide's lessons, as text to translate, and back.

    python3 lisaguide.py extract GUIDE.dc42 LESSONS
    python3 lisaguide.py build GUIDE.dc42 MSGDIR OUTDIR

LisaGuide's lessons are a compressed script, {T7}LGCSCRIPT.TEXT, made at
Apple by a debug build of LisaGuide from a source that is not in the source
zip. Its commands name things with two characters, a byte offset into a word
list, {T7}LGCScriptWords: a 2-byte size, then Pascal strings. The texts it
shows (a D command's argument after the byte $A0) are those codes too, a
digit before a word being the spaces before it (0 joins it to the one before),
DisplayCommand in apim-iminterp. {T7}LGCScriptMap holds where each lesson,
exercise and block starts and ends in the script.

GUIDE.dc42 is Apple's LisaGuide diskette, that has these files.

extract writes the distinct texts of the script, numbered, to LESSONS, the file
messages/us/LISA_OS/GUIDE_APIM/lessons.txt. Under each @@ line is a text as
it shows; an F after the number means a laid out text, shown line by line as
written, else a text whose lines are run together and wrapped, an empty line
starting a new paragraph. A G marks a text in the font of pictures, that
stays as it is.

build makes OUTDIR/LGCSCRIPT.TEXT, LGCScriptWords, LGCScriptMap,
FlrMenus.text and the demonstrations, Sim*.jrnl, from Apple's and the language's MSGDIR
(messages/NAME/LISA_OS/GUIDE_APIM):
  lessons.txt        the texts, by the numbers of the us file; one missing
                     keeps Apple's
  names.txt          lines "English = Translation": names of the simulated
                     Desktop (icons, documents, menu items) in the commands,
                     the texts of the sample documents the tests look for
                     (From:, PARTIAL DRAFT...), the user's name until it
                     is typed (YOUR NAME), and the texts of the
                     buttons (Back, Continue, Demo, Practice)
  apim-T7FlrMenus.unix.txt
                     the simulated Desktop's menus
  demos.txt          where the demonstrations' clicks and typing move to,
                     see lisajournal.py
The word list is made anew, the commands' codes changed to match, and the
map's positions moved by what the texts before them grew or shrank. With
Apple's texts, no names and Apple's menus, Apple's files are written
as they are; so they are for messages/us, whose lessons.txt is what extract
writes.
"""

import os
import re
import struct
import sys

from checkimage import contents, files, open_volume
import lisajournal

CODE = (b'!"#$%&*+,-./:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ\\^_`abcdefghijklmnopqrstuvwxyz|~'
        + bytes(range(0x80, 0xB3)))
assert len(CODE) == 128
DECODE = {c: i for i, c in enumerate(CODE)}
MAXWORDS = 128 * 128   # the offsets two characters can address

# coded names in commands: a marker, then (XY); the encoder's DCWord
# (DCBeginCommand, DCEndCommand, DCFldrCommand, DCMenuCommand, DCGoCommand)
NAME_REF = re.compile(rb'([\x84\xa7\xb7\xb8\xba\xbd\xc2\xc4|])(\??)\((..)\)')
# markers of names a user sees: icons, documents and menu items (the others
# are lessons, exercises and blocks)
SHOWN = set(b'\x84\xa7\xb8\xbd\xc4|')
# commands whose plain argument can be a name a user sees
PLAIN_ARG = re.compile(rb'([AFIMNOSX])\(([^()\x80-\xff\r\n]+)\)')
# a text a test looks for in a document: T<(From:)V(NAME)>
PATTERN_ARG = re.compile(rb'([A-Z])<\(([^()\r\n]+)\)')
# a value given to a variable: AV(NAME)(YOUR NAME)
VALUE_ARG = re.compile(rb'(AV\([A-Z]+\))\(([^()\r\n]+)\)')
# a button the script defines, with its text: OF(BACK1)(Back)(SystemFont)
BUTTON_DEF = re.compile(rb'\nOF?\([A-Z0-9]+\)\(([^()]+)\)\(SystemFont\)')
# the buttons LisaGuide defines (NewIMButton in apim-imcore), that the
# script defines again with their translated texts
BUTTONS = [(b'CONT', b'Continue'), (b'DEMO', b'Demo'), (b'PRAC', b'Practice')]

LESSONS = 'lessons.txt'
NAMES = 'names.txt'
MENUS = 'apim-T7FlrMenus.unix.txt'
DEMOS = 'demos.txt'


# ------------------------------------------------------------ Lisa text files

def read_text(data):
    """The lines of a Lisa text file: a 1 KB header, then 1 KB pages of
    CR-ended lines padded with NULs, DLE n+32 being n spaces; and for each
    line its offset in the file and how many of its spaces were packed."""
    lines, where = [], []
    for p in range(1024, len(data), 1024):
        page = data[p:p + 1024].rstrip(b'\0')
        pos = p
        for line in page.split(b'\r')[:-1] if page else []:
            n = 0
            if line.startswith(b'\x10'):
                n = line[1] - 32
                raw = len(line)
                line = b' ' * n + line[2:]
            else:
                raw = len(line)
            lines.append(line)
            where.append((pos, n))
            pos += raw + 1
    return lines, where


def write_text(lines, header):
    """A Lisa text file of LINES, with HEADER; each page keeps two bytes
    free, as the Workshop's do."""
    out = bytearray(header)
    page = bytearray()
    for line in lines:
        n = len(line) - len(line.lstrip(b' '))
        if n >= 2:
            line = b'\x10' + bytes([n + 32]) + line[n:]
        line += b'\r'
        if len(page) + len(line) > 1024 - 2:
            out += page + bytes(1024 - len(page))
            page = bytearray()
        page += line
    if page:
        out += page + bytes(1024 - len(page))
    return bytes(out)


def read_lines(path):
    """The lines of a messages file, as Lisa bytes."""
    with open(path, encoding='utf-8') as f:
        return [l.encode('mac_roman') for l in f.read().split('\n')]


# ------------------------------------------------------------ word list

def read_words(data):
    """offset -> word of a word list."""
    size = struct.unpack('>H', data[:2])[0]
    words, pos = {}, 2
    while pos < size:
        n = data[pos]
        words[pos] = data[pos + 1:pos + 1 + n]
        pos += n + 1
    return words


def word_at(code, words):
    return words[DECODE[code[0]] * 128 + DECODE[code[1]]]


def code_of(offset):
    return bytes([CODE[offset // 128], CODE[offset % 128]])


# ------------------------------------------------------------ texts

def find_texts(s, words):
    """The compressed texts of S, the script's lines joined with LF:
    (start, end, tokens), the bytes of each argument after $A0( or $A0(<;
    tokens are ('w', word), ('d', digit) and ('n',) for a line end."""
    out, i = [], 0
    while True:
        j = s.find(b'\xa0(', i)
        if j < 0:
            return out
        k = j + 2
        angle = s[k:k + 1] == b'<'
        k += angle
        start, toks = k, []
        while not ((not angle and s[k] == ord(')')) or
                   (angle and s[k:k + 2] == b'>)')):
            c = s[k]
            if c == 10:
                toks.append(('n',))
                k += 1
            elif 48 <= c <= 57:
                toks.append(('d', c - 48))
                k += 1
            else:
                toks.append(('w', word_at(s[k:k + 2], words)))
                k += 2
        out.append((start, k, toks))
        i = k


def render(toks):
    """A text as it shows (laid out): a digit is the spaces before the word
    after it; with none, a space, but none before the text's first word."""
    lines, pend, first = [''], None, True
    for t in toks:
        if t[0] == 'n':
            lines.append('')
            pend = None
        elif t[0] == 'd':
            pend = (pend or 0) + t[1]
        else:
            gap = pend if pend is not None else (0 if first else 1)
            lines[-1] += ' ' * gap + t[1].decode('mac_roman')
            pend, first = None, False
    return '\n'.join(lines)


def text_kinds(s, texts):
    """For each text: 'F' if laid out, 'G' if in the pictures' font."""
    kinds = []
    for start, _, _ in texts:
        head = s[max(0, s.rfind(b'.\n', 0, start)):start]
        k = ''
        if head.rstrip(b'(<').endswith(b'F\xa0'):
            k += 'F'
        g = head.rfind(b'C(GRAF)')
        if g >= 0 and b'CN' not in head[g:] and b'C(' not in head[g + 7:]:
            k += 'G'
        kinds.append(k)
    return kinds


def split_text(text):
    """A text as (line, [(spaces, word)]) pieces; punctuation at a word's
    end is a word of its own, joined to it."""
    out = []
    for line in text.split('\n'):
        items, pos = [], 0
        while True:
            sp = len(line) - pos - len(line[pos:].lstrip(' '))
            pos += sp
            if pos >= len(line):
                break
            end = line.find(' ', pos)
            end = len(line) if end < 0 else end
            word = line[pos:end]
            pos = end
            core = word.rstrip('.,;:!?)"')
            if core and core != word:
                items.append((sp, core))
                items += [(0, c) for c in word[len(core):]]
            else:
                items.append((sp, word))
        out.append(items)
    return out


def encode(text, pieces):
    """A text's bytes in the script; PIECES gives the codes a word is made
    of. The first word of every line has its spaces as a digit."""
    out = []
    for n, items in enumerate(split_text(text)):
        if n:
            out.append(b'\n')
        for i, (sp, word) in enumerate(items):
            if i == 0 or sp != 1:
                while sp > 9:
                    out.append(b'9')
                    sp -= 9
                out.append(bytes([48 + sp]))
            for j, code in enumerate(pieces(word.encode('mac_roman'))):
                if j:
                    out.append(b'0')
                out.append(code)
    return b''.join(out)


# ------------------------------------------------------------ messages

def read_lessons(path):
    """number -> text of a lessons file."""
    out, num, cur = {}, None, []
    with open(path, encoding='utf-8') as f:
        lines = f.read().split('\n')
    if lines[-1] == '':
        lines.pop()
    for line in lines + ['@@ end']:
        if line.startswith('@@ '):
            if num is not None:
                if cur and cur[-1] == '':
                    cur.pop()
                out[num] = '\n'.join(cur)
            num = line.split()[1]
            num = int(num) if num.isdigit() else None
            cur = []
        elif num is not None:
            cur.append(line)
    return out


def read_names(path):
    out = {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line.strip() or line.startswith(';'):
                continue
            a, b = line.split(' = ')
            out[a.encode('mac_roman')] = b.encode('mac_roman')
    return out


def distinct(texts, kinds):
    """The distinct texts, in order, with their kinds."""
    seen = {}
    for (_, _, toks), k in zip(texts, kinds):
        t = render(toks)
        seen.setdefault(t, set()).update(k)
    return [(t, ''.join(sorted(k))) for t, k in seen.items()]


def apple_files(guide):
    """Apple's script, word list, map and menus."""
    c = contents(guide)
    return [c['{T7}' + n.upper()] for n in
            ('LGCSCRIPT.TEXT', 'LGCScriptWords', 'LGCScriptMap',
             'FlrMenus.text')]


def extract(guide, out):
    sdata, wdata, _, _ = apple_files(guide)
    lines, _ = read_text(sdata)
    s = b'\n'.join(lines)
    texts = find_texts(s, read_words(wdata))
    with open(out, 'w', encoding='utf-8') as f:
        f.write("; LisaGuide's lessons, the texts of {T7}LGCSCRIPT.TEXT; see "
                "scripts/host/lisaguide.py\n\n")
        for n, (t, k) in enumerate(distinct(texts, text_kinds(s, texts)), 1):
            f.write('@@ %d%s\n%s\n\n' % (n, ' ' + k if k else '', t))


# ------------------------------------------------------------ build

UNSAFE_FIRST = b'*<'


class Words:
    """A new word list: the names first, then as many of the texts' words
    as fit, the others made of pieces of those."""

    def __init__(self, names, text_words):
        self.data = bytearray(2)
        self.index = {}
        for w in names:
            self.add(w)
        chars = sorted({bytes([c]) for w in text_words for c in w})
        for c in chars:
            self.add(c)
        room = MAXWORDS - 1 - len(self.data)
        best = sorted(text_words, key=lambda w: -text_words[w] * len(w))
        for w in best:
            if w not in self.index and len(w) + 1 <= room:
                self.add(w)
                room -= len(w) + 1

    def add(self, w):
        if w not in self.index:
            assert len(w) < 256
            self.skip_unsafe()
            self.index[w] = len(self.data)
            self.data += bytes([len(w)]) + w
            assert len(self.data) <= MAXWORDS, 'word list too big'

    def skip_unsafe(self):
        """Fills the offsets whose codes start with * or <, which no word can
        use: LisaGuide reads an argument that starts with them, as in
        B∑(**) or G∑(<a), as a comment or a <...> argument, and misses the
        name or label in it."""
        for c in UNSAFE_FIRST:
            lo = CODE.index(c) * 128
            if lo <= len(self.data) < lo + 128:
                filler = lo + 128 - len(self.data) - 1
                self.data += bytes([filler]) + b'\0' * filler

    def code(self, w):
        return code_of(self.index[w])

    def pieces(self, w):
        """The codes of W, whole or as the longest pieces from its start."""
        if w in self.index:
            return [self.code(w)]
        out, pos = [], 0
        while pos < len(w):
            for end in range(len(w), pos, -1):
                if w[pos:end] in self.index:
                    out.append(self.code(w[pos:end]))
                    pos = end
                    break
        return out

    def bytes(self):
        d = bytearray(self.data)
        d[0:2] = struct.pack('>H', len(d))
        return bytes(d)


def demos(guide, msgdir, put):
    """The demonstrations, Sim*.jrnl, with the changes of demos.txt."""
    dpath = os.path.join(msgdir, DEMOS)
    changes, menus = lisajournal.read_changes(dpath) \
        if os.path.exists(dpath) else ({}, None)
    vol = open_volume(guide)
    names = set()
    for r in files(vol):
        name = r['name']
        if name.upper().endswith('.JRNL'):
            names.add(name[4:].upper()[:-5])
            put(name[4:], lisajournal.translate(
                name[4:], vol.read_file(r['sfile']), changes, menus))
    unknown = set(changes) - names
    if unknown:
        sys.exit('demos.txt: no journals %s' % sorted(unknown))


def build(guide, msgdir, outdir):
    sdata, wdata, mdata, fdata = apple_files(guide)
    os.makedirs(outdir, exist_ok=True)

    def put(name, data):
        with open(os.path.join(outdir, name), 'wb') as f:
            f.write(data)

    demos(guide, msgdir, put)

    # the menus
    flines, _ = read_text(fdata)
    mpath = os.path.join(msgdir, MENUS)
    new_menus = read_lines(mpath) if os.path.exists(mpath) else flines
    new_menus = [l for l in new_menus if l != b'\xff']
    while new_menus and new_menus[-1] == b'' and len(new_menus) > len(flines):
        new_menus.pop()
    put('FlrMenus.text', fdata if new_menus == flines
        else write_text(new_menus, fdata[:1024]))

    lpath, npath = (os.path.join(msgdir, f) for f in (LESSONS, NAMES))
    lines, where = read_text(sdata)
    s = b'\n'.join(lines)
    old_words = read_words(wdata)
    texts = find_texts(s, old_words)
    kinds = text_kinds(s, texts)
    numbers = {t: n for n, (t, _) in enumerate(distinct(texts, kinds), 1)}
    trans = read_lessons(lpath) if os.path.exists(lpath) else {}
    names = read_names(npath) if os.path.exists(npath) else {}
    names = {a: b for a, b in names.items() if a != b}
    new_texts = [trans.get(numbers[render(toks)], render(toks))
                 for _, _, toks in texts]
    if not names and new_texts == [render(toks) for _, _, toks in texts]:
        # Apple's lessons, as they are
        put('LGCSCRIPT.TEXT', sdata)
        put('LGCScriptWords', wdata)
        put('LGCScriptMap', mdata)
        return

    # the edits: the texts, the coded names and the plain names
    in_text = [(a, b) for a, b, _ in texts]

    def outside(i):
        return all(not (a <= i < b) for a, b in in_text)

    refs = [m for m in NAME_REF.finditer(s) if outside(m.start())]
    plain = [m for m in PLAIN_ARG.finditer(s)
             if outside(m.start()) and m.group(2) in names]
    plain += [m for m in VALUE_ARG.finditer(s)
              if outside(m.start()) and m.group(2) in names]
    plain += [m for m in PATTERN_ARG.finditer(s)
              if outside(m.start()) and m.group(2) in names]
    buttons = [m for m in BUTTON_DEF.finditer(s) if m.group(1) in names]

    def shown_name(m):
        w = word_at(m.group(3), old_words)
        return names.get(w, w) if m.group(1)[0] in SHOWN else w

    name_words = []
    for m in refs:
        name_words.append(shown_name(m))
    text_words = {}
    for t in new_texts:
        for items in split_text(t):
            for _, w in items:
                w = w.encode('mac_roman')
                text_words[w] = text_words.get(w, 0) + 1
    wl = Words(name_words, text_words)

    edits = []
    for (a, b, _), t in zip(texts, new_texts):
        edits.append((a, b, encode(t, wl.pieces)))
    for m in refs:
        edits.append((m.start(3), m.end(3), wl.code(shown_name(m))))
    for m in plain:
        edits.append((m.start(2), m.end(2), names[m.group(2)]))
    for m in buttons:
        edits.append((m.start(1), m.end(1), names[m.group(1)]))
    # LisaGuide's own buttons defined again, after the script's last
    # button definition at its start
    after = list(BUTTON_DEF.finditer(s))[1].end()
    after = s.index(b'\n', after)
    edits.append((after, after, b''.join(
        b'\nOF(%s)(%s)(SystemFont).' % (key, names[text])
        for key, text in BUTTONS if text in names)))
    edits.sort()

    out, last, shifts = bytearray(), 0, []
    for a, b, new in edits:
        assert a >= last, 'overlapping edits'
        out += s[last:a]
        shifts.append((b, len(out) + len(new) - b))
        out += new
        last = b
    out += s[last:]
    new_lines = bytes(out).split(b'\n')
    assert max(len(l) for l in new_lines) < 250, 'script line too long'
    new_script = write_text(new_lines, sdata[:1024])

    # the map: each position, an offset in the script after its header,
    # moved to where the same command is in the new one
    _, new_where = read_text(new_script)
    starts = [0]
    for l in lines:
        starts.append(starts[-1] + len(l) + 1)
    new_starts = [0]
    for l in new_lines:
        new_starts.append(new_starts[-1] + len(l) + 1)

    def joined(fpos):
        i = max(k for k, (p, _) in enumerate(where) if p <= fpos)
        p, n = where[i]
        col = fpos - p
        if n >= 2:
            col = n + col - 2 if col >= 2 else 0
        return starts[i] + col

    def file_pos(j):
        i = max(k for k, st in enumerate(new_starts[:-1]) if st <= j)
        p, n = new_where[i]
        col = j - new_starts[i]
        if n >= 2:
            col = 2 + col - n if col >= n else 0
        return p + col

    def moved(j):
        for a, b, _ in edits:
            assert not (a <= j < b), 'map position inside an edit'
        d = 0
        for end, delta in shifts:
            if end <= j:
                d = delta
        return j + d

    new_map = bytearray(mdata)
    for r in map_positions(mdata):
        v = struct.unpack('>L', mdata[r:r + 4])[0]
        if v == 0:
            continue
        fpos = (v & 0xFFFFFF) + 1024
        nv = (v & 0xFF000000) | (file_pos(moved(joined(fpos))) - 1024)
        struct.pack_into('>L', new_map, r, nv)

    put('LGCSCRIPT.TEXT', new_script)
    put('LGCScriptWords', wl.bytes())
    put('LGCScriptMap', bytes(new_map))



def map_positions(m):
    """The offsets in the lesson map M of every location's start and end:
    a lesson table, its records pointing to exercise tables, theirs to
    block tables; a table is 5 integers, then records of a 10-byte name,
    the start, the end and the address of the table under it."""
    out, seen = [], set()

    def table(p):
        if p == 0 or p in seen:
            return
        seen.add(p)
        n, _, _, _, size = struct.unpack('>5h', m[p:p + 10])
        assert size == 22, size
        for i in range(n):
            r = p + 10 + i * size
            out.extend([r + 10, r + 14])
            table(struct.unpack('>L', m[r + 18:r + 22])[0])

    table(struct.unpack('>L', m[4:8])[0])
    return out


if __name__ == '__main__':
    if sys.argv[1:2] == ['extract'] and len(sys.argv) == 4:
        extract(*sys.argv[2:])
    elif sys.argv[1:2] == ['build'] and len(sys.argv) == 5:
        build(*sys.argv[2:])
    else:
        sys.exit(__doc__)
