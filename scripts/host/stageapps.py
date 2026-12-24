"""Gathers what the apps step adds to the build disk, in a folder for
mkbuilddisk.py:
    python3 stageapps.py OUT_DIR SOURCE_DIR EXEC_DIR [PREFIX...]
- SOURCE_DIR, the patched CHM source (Lisa_Source): the sources of the
  applications that have diskettes of their own and of InstallTool, the
  ones stage.py leaves out of the build disk: in OUT_DIR/Lisa_Source
- EXEC_DIR, our exec files for the apps: in OUT_DIR/exec
With PREFIXes, the sources whose Lisa names start with them in place of those
of the applications, as the guide step takes APIM/, LisaGuide's.
"""
import os
import shutil
import sys

import sourcelist

APPS = ('APLP/', 'APLL/', 'APLT/', 'APLW/', 'APLD/', 'APBG/', 'TKIN/')


def main(out, src, execs, *prefixes):
    prefixes = tuple(prefixes) or APPS
    if os.path.exists(out):
        shutil.rmtree(out)
    n = 0
    for path, name in sourcelist.source_files(src):
        if not name.startswith(prefixes):
            continue
        dst = os.path.join(out, 'Lisa_Source', os.path.relpath(path, src))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(path, dst)
        n += 1
    for f in sorted(os.listdir(execs)):
        if f.upper().endswith('.TEXT'):
            os.makedirs(os.path.join(out, 'exec'), exist_ok=True)
            shutil.copyfile(os.path.join(execs, f), os.path.join(out, 'exec', f))
            n += 1
    names = [nm for _p, nm in sourcelist.source_files(out)]
    assert len(names) == len(set(names)), 'two files with one Lisa name'
    assert len(names) == n, (len(names), n)
    print(n, 'files')


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
