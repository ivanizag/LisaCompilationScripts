"""Writes an exec file that deletes, with the Workshop's File Manager, the
files of a volume whose names start with one of the PREFIXes, one by one, as
a delete with = would page its list of files:
    python3 mkdelete.py VOLUME.image OUT.TEXT PREFIX...
The apps step deletes so the OS sources and objects, which the applications
don't use, to have room on the build disk to compile them.
"""
import sys

from checkimage import contents


def main(image, out, *prefixes):
    names = sorted(n for n in contents(image)
                   if n.upper().startswith(tuple(p.upper() for p in prefixes)))
    # as LOS/TEXT deletes: the Y of one file and the next delete on a line
    lines = ['$EXEC', '{Deletes the files of ' + ', '.join(prefixes) +
             ', made by scripts/host/mkdelete.py}']
    command = 'F{ilemgr}'
    for n in names:
        assert not set(n) & set('{}~$'), n
        lines.append(command + 'D{elete}' + n)
        command = 'Y{es}'
    lines += [command + 'Q{uit}', '$ENDEXEC']
    with open(out, 'w', newline='') as f:
        f.write('\r'.join(lines) + '\r')
    print(len(names), 'files to delete')


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
