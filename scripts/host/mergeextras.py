"""Makes the message folder of a build with patches (make PATCHES=yes): the
message files of a language, with the extra texts that the patched code reads
merged in, so the build without patches never sees them:

    python3 mergeextras.py MESSAGES_DIR FALLBACK_DIR EXTRAS_DIR EXTRAS_FALLBACK OUT_DIR

OUT_DIR gets every message file of FALLBACK_DIR (messages/us), from
MESSAGES_DIR when it has it, as stagetext.py would take them. Then each file of
EXTRAS_DIR (patches/messages/NAME), or of EXTRAS_FALLBACK (patches/messages/us)
when EXTRAS_DIR lacks it, is merged into the file with the same path: an
entry of the extras replaces the entry with the same number, and one with a
new number goes before the menus. The extras files have only entries, with
comments; a part of them with no number (a comment) is left out. An extras
file whose first line is "; whole file" replaces the whole message file
instead, without its comment lines at the start: for the files that are not
in entries, such as the dialogs.

The parts of a message file are separated by blank lines: the first is the
header, and those from the lone 0 on are the menus.
"""
import os
import re
import shutil
import sys


def files(folder):
    """The paths of the files under folder, relative to it."""
    found = []
    for d, _, names in os.walk(folder):
        for n in names:
            found.append(os.path.relpath(os.path.join(d, n), folder))
    return sorted(found)


def parts(text):
    """The text's parts, as lists of lines, split at blank lines."""
    result, cur = [], []
    for line in text.split('\n'):
        if line.strip() == '':
            if cur:
                result.append(cur)
                cur = []
        else:
            cur.append(line)
    if cur:
        result.append(cur)
    return result


def number(part):
    """The entry number of a part: its first line that is not a comment."""
    for line in part:
        if not line.startswith(';'):
            m = re.match(r'(\d+)\b', line)
            return m.group(1) if m else None
    return None


def merge(text, extras, name):
    ps = parts(text)
    # the menus start at the first part after the header whose first line
    # is a lone 0
    menus = len(ps)
    for i in range(1, len(ps)):
        first = [l for l in ps[i] if not l.startswith(';')]
        if first and first[0].strip() == '0':
            menus = i
            break
    for extra in parts(extras):
        n = number(extra)
        if n is None:
            continue
        at = [i for i in range(1, menus) if number(ps[i]) == n]
        if at:
            ps[at[0]] = extra
        else:
            ps.insert(menus, extra)
            menus += 1
        print(f'{name}: {"replaced" if at else "added"} {n}')
    return '\n\n'.join('\n'.join(p) for p in ps) + '\n'


def main(messages, fallback, extras, extras_fallback, out):
    if os.path.isdir(out):
        shutil.rmtree(out)
    for rel in files(fallback):
        src = os.path.join(messages, rel)
        if not os.path.exists(src):
            src = os.path.join(fallback, rel)
        os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
        shutil.copyfile(src, os.path.join(out, rel))
    extra_files = {}
    for folder in (extras_fallback, extras):
        if os.path.isdir(folder):
            for rel in files(folder):
                extra_files[rel] = os.path.join(folder, rel)
    for rel, path in sorted(extra_files.items()):
        target = os.path.join(out, rel)
        if not os.path.exists(target):
            sys.exit(f'{path}: no message file {rel} to merge it into')
        with open(target, encoding='utf-8') as f:
            text = f.read()
        with open(path, encoding='utf-8') as f:
            extra = f.read()
        if extra.startswith('; whole file\n'):
            lines = extra.split('\n')
            while lines and lines[0].startswith(';'):
                lines.pop(0)
            merged = '\n'.join(lines)
            print(f'{rel}: replaced whole')
        else:
            merged = merge(text, extra, rel)
        with open(target, 'w', encoding='utf-8') as f:
            f.write(merged)


if __name__ == '__main__':
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:])
