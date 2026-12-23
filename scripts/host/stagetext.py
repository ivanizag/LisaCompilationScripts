"""Stages the message files of a messages/ folder for a text step, in the
Lisa's character set, with the exec file that uses them (LOS/TEXT for the
Office System, LOS/APPTEXT for the applications):

    python3 stagetext.py MESSAGES_DIR FALLBACK_DIR EXEC_FILE OUT_DIR

Each file of MESSAGES_DIR has the path of the source file it replaces under
Lisa_Source, in UTF-8. Each file the exec file copies from MSG/ is staged:
from MESSAGES_DIR, or from FALLBACK_DIR (messages/us) when MESSAGES_DIR
doesn't have it, so a language can leave a program in English. It goes to
OUT_DIR with MSG- before its name, so that mkbuilddisk.py puts it on the
disk as MSG/ and its Lisa name, where the exec file copies it over the
source file. The other files of MESSAGES_DIR are for the other text step.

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
import re
import shutil
import sys

from sourcelist import lisa_name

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


def message_files(folder):
    """The message files of a folder, by their Lisa name."""
    out = {}
    for dirpath, _dirs, names in os.walk(folder):
        for name in names:
            out[lisa_name(name)] = os.path.join(dirpath, name)
    return out


def main(messages, fallback, exec_file, out):
    with open(exec_file, 'rb') as f:
        copied = sorted(set(re.findall(r'C\{opy\}MSG/([^\r{]+)',
                                       f.read().decode('ascii'))))
    own, other = message_files(messages), message_files(fallback)
    errors = []
    files = []
    fallen = 0
    for lisa in copied:
        path = own.get(lisa)
        if path is None:
            path = other.get(lisa)
            fallen += 1
        if path is None:
            errors.append(f'{exec_file}: no message file for MSG/{lisa}')
            continue
        name = os.path.basename(path)
        assert lisa_name('MSG-' + name) == 'MSG/' + lisa, name
        raw, errs = convert(path)
        errors += errs
        files.append(('MSG-' + name, raw))
    if errors:
        sys.exit('\n'.join(errors))
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    for name, raw in files:
        with open(os.path.join(out, name), 'wb') as f:
            f.write(raw)
    shutil.copyfile(exec_file, os.path.join(out, os.path.basename(exec_file)))
    print(len(files), 'message files from', os.path.basename(messages.rstrip('/')),
          f'({fallen} from {os.path.basename(fallback.rstrip("/"))})' if fallen else '')


if __name__ == '__main__':
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
