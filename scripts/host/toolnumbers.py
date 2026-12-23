"""Puts back Apple's tool numbers in the source after Alex Anderson's
patch_files.py:
    python3 toolnumbers.py SOURCE_DIR
His patches renumber LisaWrite (1), LisaGraph (2), LisaCalc (3), LisaList (5)
and LisaTerminal (10) as 105, 108, 107, 103 and 104, so that his builds could
be installed next to Apple's tools. Here the applications are built as
Apple's, so their files, {T3}tables and so on, keep Apple's names, and
LCORBGLIB, which LisaCalc and LisaGraph share, looks for those.
"""
import os
import sys

# the source file (as patch_files.py names it), and what his patches put
# there: what to put back and how many times
RENUMBERED = {
    'APLL-INITFEX': [('{t103}', '{t5}', 2)],
    'APLT-INIT': [('{T104}', '{T10}', 2)],
    'APLW-SP-VERIFY': [('{t105}', '{t1}', 1)],
    'APLW-UNITLOTUS': [('{T105}', '{T1}', 2)],
    'APLW-UNITSCRAP': [('{t105}', '{t1}', 1), ('{T105}', '{T1}', 2)],
    'APLW-UNITSPELL': [('{t105}', '{t1}', 1), ('{T105}', '{T1}', 2)],
    'APLW-UNITSRCH': [('{T105}', '{T1}', 1)],
    'APLC-LCFILER': [('{T108}', '{T2}', 1), ('{T107}', '{T3}', 1)],
    'APLC-MM-LEX': [('{T108}', '{T2}', 1), ('{T107}', '{T3}', 1)],
    'APLC-APPDIBOX': [('{T107}', '{T3}', 5)],
}


def main(src):
    found = {}
    for dirpath, _dirs, files in os.walk(src):
        for f in files:
            key = f.upper().split('.')[0]
            if key in RENUMBERED:
                assert key not in found, ('two files for', key)
                found[key] = os.path.join(dirpath, f)
    missing = set(RENUMBERED) - set(found)
    assert not missing, ('not found', missing)
    for key, path in sorted(found.items()):
        with open(path, encoding='iso-8859-1', newline='') as f:
            text = f.read()
        for new, old, count in RENUMBERED[key]:
            assert text.count(new) == count, (path, new, text.count(new))
            text = text.replace(new, old)
        with open(path, 'w', encoding='iso-8859-1', newline='') as f:
            f.write(text)
    print(len(found), "files with Apple's tool numbers again")


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
