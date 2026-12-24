#!/usr/bin/env python3
"""Puts the documentation in the folder the zip is made from:

  zipdocs.py DIR DOCS LICENCE IZLISA_COMMIT

README.txt from DOCS, with the commit of this
repository it is built from (with -dirty if it has changes), today's date and
izlisa's commit; LICENCE, the licence agreement of the source; and SHA256SUMS,
the checksum of every image in DIR, as sha256sum -c reads it."""
import datetime, hashlib, os, shutil, subprocess, sys

d, docs, licence, izlisa = sys.argv[1:]
repo = os.path.dirname(os.path.abspath(docs))
def git(*a):
    return subprocess.run(['git', '-C', repo] + list(a), capture_output=True,
                          text=True).stdout.strip()
commit = git('rev-parse', '--short', 'HEAD') or 'unknown'
if git('status', '--porcelain', '--untracked-files=no'):
    commit += '-dirty'

text = open(os.path.join(docs, 'README.txt'), encoding='utf-8').read()
text = (text.replace('@COMMIT@', commit)
            .replace('@DATE@', datetime.date.today().isoformat())
            .replace('@IZLISA@', izlisa[:7]))
open(os.path.join(d, 'README.txt'), 'w', encoding='utf-8').write(text)
shutil.copy(licence, d)

sums = []
for root, dirs, names in os.walk(d):
    dirs.sort()
    for n in sorted(names):
        if n.endswith(('.dc42', '.image')):
            p = os.path.join(root, n)
            h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            sums.append('%s  %s\n' % (h, os.path.relpath(p, d)))
open(os.path.join(d, 'SHA256SUMS'), 'w').write(''.join(sums))
print('%d images, built from %s' % (len(sums), commit))
