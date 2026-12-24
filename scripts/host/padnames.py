"""Makes the exec files that fill the applications' diskettes in a build
with patches (make PATCHES=yes), where the patched InstallTool asks for the
name of the stationery pad after the tool's name:

    python3 padnames.py MESSAGES_DIR EXEC_DIR OUT_DIR

MESSAGES_DIR is the merged message folder (mergeextras.py). The pad's name
comes from entry 751 of the Desktop Manager's message file, the one the
Desktop Manager uses for the pads it makes: a # in it is where the tool's
name goes (Hoja de # gives Hoja de LisaWrite), else the word follows the name
(LisaWrite Paper). Each exec file of EXEC_DIR goes to OUT_DIR with the name
typed after the line that gives the tool's name, in the Lisa's characters.
"""
import os
import sys

from stagetext import convert

DESKTOP_ALERTS = 'APPS/APDM/APDM-ALERT.TEXT.unix.txt'


def pad_word(messages):
    """The text of entry 751 of the Desktop Manager's message file."""
    with open(os.path.join(messages, DESKTOP_ALERTS), encoding='utf-8') as f:
        lines = f.read().split('\n')
    for i, line in enumerate(lines):
        if line.strip() == '751' and (i == 0 or lines[i - 1].strip() == ''):
            for text in lines[i + 1:]:
                if not text.startswith(';'):
                    return text.rstrip()
    sys.exit(f'{DESKTOP_ALERTS} has no entry 751')


def main(messages, exec_dir, out):
    word = pad_word(messages)
    os.makedirs(out, exist_ok=True)
    for name in sorted(os.listdir(exec_dir)):
        with open(os.path.join(exec_dir, name), 'rb') as f:
            lines = f.read().split(b'\r')
        tool = [i for i, l in enumerate(lines) if l.endswith(b'{Tool name}')]
        if not tool:
            # LisaGuide's diskette: no InstallTool, so no pad
            with open(os.path.join(out, name), 'wb') as f:
                f.write(b'\r'.join(lines))
            continue
        if len(tool) != 1:
            sys.exit(f'{name}: more than one line with the tool name')
        tool_name = lines[tool[0]][:-len(b'{Tool name}')].decode('ascii')
        pad = word.replace('#', tool_name) if '#' in word \
            else f'{tool_name} {word}'
        # the name in the Lisa's characters, as the message files
        path = os.path.join(out, name + '.pad')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(pad)
        pad_bytes, errors = convert(path)
        os.remove(path)
        if errors:
            sys.exit(f'{name}: the pad name {pad!r} has no Lisa code')
        lines.insert(tool[0] + 1, pad_bytes + b'{Stationery name}')
        with open(os.path.join(out, name), 'wb') as f:
            f.write(b'\r'.join(lines))
        print(f'{name}: {pad}')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
