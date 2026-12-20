"""Puts the message files of a messages/ folder over the source, from UTF-8
to the Lisa's character set:

    python3 putmessages.py MESSAGES_DIR SOURCE_DIR

Each file of MESSAGES_DIR goes to the same path under SOURCE_DIR (the
patched Lisa_Source), which must already hold a file there.

The Lisa's characters above 127 are the Macintosh's (Mac Roman): the
Spanish keyboard layout of LIBHW/LEGENDS gives $96 for n with tilde, $84
for N with tilde, $C0 and $C1 for the inverted question and exclamation
marks, as Mac Roman has them. The Lisa has only the first ones, up to $D8:
the Calculator's alert file uses $D7, and later Macintosh additions such as
the euro sign ($DB) are not on it. A character with no Lisa code stops it,
with its file and line.

The files of the source end in a $FF, where the transfer
(sourcelist.lisa_lines) ends them; the message files go without it.
"""
import os
import sys

# The last character code of the Lisa's character set
LISA_LAST = 0xD8


def convert(path):
    """The file's text in the Lisa's character set."""
    with open(path, encoding='utf-8') as f:
        lines = f.read().split('\n')
    out = []
    errors = []
    for n, line in enumerate(lines, 1):
        try:
            raw = line.encode('mac_roman')
        except UnicodeEncodeError as e:
            errors.append(f'{path}:{n}: {line[e.start]!r} has no Lisa code')
            continue
        bad = [c for c in raw if c > LISA_LAST]
        if bad:
            ch = bytes([bad[0]]).decode('mac_roman')
            errors.append(f'{path}:{n}: {ch!r} has no Lisa code')
            continue
        out.append(raw)
    return b'\n'.join(out), errors


def main(messages, source):
    errors = []
    files = []
    for dirpath, _dirs, names in os.walk(messages):
        for name in names:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, messages)
            dst = os.path.join(source, rel)
            if not os.path.isfile(dst):
                errors.append(f'{path}: no {rel} in the source to replace')
                continue
            raw, errs = convert(path)
            errors += errs
            files.append((dst, raw))
    if errors:
        sys.exit('\n'.join(errors))
    for dst, raw in files:
        with open(dst, 'wb') as f:
            f.write(raw)
    print(len(files), 'message files from', os.path.basename(messages.rstrip('/')))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
