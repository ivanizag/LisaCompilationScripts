"""Gathers the source files the build disk for the five Office System
diskettes holds, in a folder for mkbuilddisk.py:

    python3 stage.py OUT_DIR SOURCE_DIR ALEX_DIR EXEC_DIR

- SOURCE_DIR, the patched CHM source (Lisa_Source), without the applications
  that have diskettes of their own, LisaGuide, InstallTool and the alert tool
  (Workshop diskettes 8 and 9 have those two): in OUT_DIR/Lisa_Source
- ALEX_DIR, the src folder of Alex Anderson's repository: his build scripts,
  PACKSEG and the library sources he recreated: in OUT_DIR/alex
- EXEC_DIR, our exec files, not those of its subfolders: in OUT_DIR/exec
"""
import os
import shutil
import sys

import sourcelist

SKIP = ('APLP/', 'APLL/', 'APLT/', 'APLW/', 'APLD/', 'APBG/', 'APIM/',
        'TKIN/', 'TKALERT.')


def main(out, src, alex, execs):
    if os.path.exists(out):
        shutil.rmtree(out)
    n = skipped = 0
    for path, name in sourcelist.source_files(src):
        if name.startswith(SKIP):
            skipped += 1
            continue
        dst = os.path.join(out, 'Lisa_Source', os.path.relpath(path, src))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(path, dst)
        n += 1
    for folder, tag in ((alex, 'alex'), (execs, 'exec')):
        for dirpath, dirs, files in os.walk(folder):
            if tag == 'exec':
                # only the exec folder itself: exec/text is the text step's
                dirs.clear()
            for f in files:
                dst = os.path.join(out, tag,
                                   os.path.relpath(dirpath, folder), f)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(dirpath, f), dst)
                n += 1
    names = [nm for _p, nm in sourcelist.source_files(out)]
    assert len(names) == len(set(names)), 'two files with one Lisa name'
    assert len(names) == n, (len(names), n)
    print(n, 'files,', skipped, 'left out')


if __name__ == '__main__':
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
