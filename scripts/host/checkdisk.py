"""
checkdisk: reads a build disk made by mkbuilddisk back and checks it against
the volume it started from, the source files and the copied files: the
catalog tree, every file's contents and records, that the files already
there are untouched, that no UID repeats, the bitmap and the counts.

    python3 checkdisk.py BASE.image OUT.image SOURCE_DIR [COPY ...]
"""

import sys

from lisavol import (BLOCK, FILEENTRY, KEY_SIZE, logical_to_physical, NODE_BLKS, Volume, key_sort,
                     parse_record)
from mkbuilddisk import copied_file, text_file
from sourcelist import lisa_lines, source_files


def readable(v, p):
    """Whether page p is on the image: on a volume whose size is not a
    multiple of 16 the driver's interleave puts some of the last pages past
    its end."""
    return logical_to_physical(p + v.firstblock) < v.blocks


def pages_in_use(v):
    used = set()
    for p in range(v.mddf["bitmap_size"]):
        if readable(v, p):
            lab, _ = v.read_page(p)
            if lab.fileid != 0:
                used.add(p)
    return used


def bitmap_set(v):
    bm = v.read_bitmap()
    return {p for p in range(v.mddf["bitmap_size"])
            if (bm[p // 8] >> (p % 8)) & 1}


def main(base, out, srcdir, *copies):
    e = Volume(base)
    v = Volume(out)
    errors = 0

    def bad(msg):
        nonlocal errors
        errors += 1
        print("ERROR:", msg)

    # The tree: levels, order and sibling links
    levels = {}
    for depth, node in v.walk_tree():
        levels.setdefault(depth, []).append(node)
        if node["offs"][0] != 0:
            bad("node %d offsets start at %d" % (node["page"],
                                                 node["offs"][0]))
        for i, lab in enumerate(node["labels"]):
            if lab.fileid != 4 or lab.abspage != node["page"] + i:
                bad("node %d label %d: %r" % (node["page"], i, lab))
    for depth, nodes in levels.items():
        for i, n in enumerate(nodes):
            want_prior = nodes[i - 1]["page"] if i else -1
            want_next = nodes[i + 1]["page"] if i + 1 < len(nodes) else -1
            if (n["prior"], n["next"]) != (want_prior, want_next):
                bad("node %d links %d,%d not %d,%d" % (
                    n["page"], n["prior"], n["next"], want_prior, want_next))
    recs = [r for _, r in v.leaf_records()]
    keys = [key_sort(r[:KEY_SIZE]) for r in recs]
    if keys != sorted(keys) or len(set(keys)) != len(keys):
        bad("leaf records out of order or repeated")
    # Every non-leaf key is the low key of its child
    for depth, nodes in levels.items():
        for n in nodes:
            if n["kind"] != 1:
                continue
            for i in range(n["nkeys"]):
                o = n["offs"][i]
                child = int.from_bytes(n["data"][o:o + 4], "big", signed=True)
                key = n["data"][o + 4:o + 4 + KEY_SIZE]
                c = v.read_node(child)
                lo = c["data"][4:4 + KEY_SIZE] if c["kind"] else \
                    c["data"][:KEY_SIZE]
                if key != lo:
                    bad("non-leaf key %d of node %d is not its child's"
                        % (i, n["page"]))

    # The old records are all there, and their files read as before
    old = {r for _, r in e.leaf_records()}
    if not old <= set(recs):
        bad("records of the base volume are missing")
    for r in map(parse_record, old):
        if r["etype"] != FILEENTRY:
            continue
        try:
            before = e.read_file(r["sfile"])
        except AssertionError:
            # A file whose map the reader can't follow: system.IUDirectory
            # after the build, 0 bytes in the catalog with the map of its
            # old pages. Its s-list entry and leader page are as they were.
            hint = e.slist_entry(r["sfile"])[0]
            (elab, edata), (vlab, vdata) = e.read_page(hint), v.read_page(hint)
            if e.slist_entry(r["sfile"]) != v.slist_entry(r["sfile"]) or \
                    repr(elab) != repr(vlab) or edata != vdata:
                bad("%s of the base volume changed" % r["name"])
            continue
        if before != v.read_file(r["sfile"]):
            bad("%s of the base volume changed" % r["name"])

    byname = {parse_record(r)["name"]: parse_record(r) for r in recs}

    # Every copied file reads back as the original, with its records
    for spec in copies:
        name, content, size, hentry, tail = copied_file(spec)
        r = byname.get(name)
        if r is None:
            bad("%s is not in the catalog" % name)
            continue
        raw = [x for x in recs if parse_record(x)["name"] == name][0]
        hint = v.slist_entry(r["sfile"])[0]
        _, leader = v.read_page(hint)
        off = v.mddf["hentry_offset"]
        h = leader[off:off + len(hentry)]
        if v.read_file(r["sfile"]) != content:
            bad("%s reads back different" % name)
        if raw[40:64] != tail or v.slist_entry(r["sfile"])[2] != size:
            bad("%s catalog record or size differs" % name)
        if h[42:] != hentry[42:] or v.hints(hint)["name"] != name:
            bad("%s hints differ" % name)

    # Every source file reads back as expected
    files = source_files(srcdir)
    for path, name in files:
        r = byname.get(name)
        if r is None:
            bad("%s is not in the catalog" % name)
            continue
        with open(path, "rb") as f:
            want = text_file(lisa_lines(f.read()))
        got = v.read_file(r["sfile"])
        hint, faddr, fsize, ver = v.slist_entry(r["sfile"])
        h = v.hints(hint)
        if got != want:
            bad("%s reads back different" % name)
        if (r["fsize"], r["psize"]) != (len(want), len(want)):
            bad("%s catalog sizes %d %d" % (name, r["fsize"], r["psize"]))
        if fsize != len(want) or h["name"] != name:
            bad("%s s-list or hints wrong" % name)
        lab, _ = v.read_page(hint)
        if lab.fileid != (-r["sfile"]) & 0xFFFF:
            bad("%s leader label %r" % (name, lab))

    # The bitmap and the counts
    used = pages_in_use(v)
    bits = bitmap_set(v)
    gone = [p for p in bits if not readable(v, p)]
    if gone:
        bad("pages past the end of the image are allocated: %s" % gone)
    eused, ebits = pages_in_use(e), bitmap_set(e)
    # Pages the base volume had free in its bitmap but still labelled (after
    # the build, the pages of deleted files keep their labels) may now be
    # taken; nothing else may disagree that did not before
    if not (used ^ bits) <= (eused ^ ebits):
        bad("bitmap and labels disagree: %s"
            % sorted((used ^ bits) - (eused ^ ebits))[:20])
    if not ebits <= bits:
        bad("pages of the base volume were freed: %s" % sorted(ebits - bits)[:20])
    newids = {r["sfile"] for r in map(parse_record, recs)
              if r["etype"] == FILEENTRY} - \
             {r["sfile"] for r in map(parse_record, old) if r["etype"] == FILEENTRY}
    newids |= {(-i) & 0xFFFF for i in newids}
    tree = {n["page"] + i for nodes in levels.values() for n in nodes
            for i in range(NODE_BLKS)}
    stray = [p for p in sorted(bits - ebits)
             if p not in tree and v.read_page(p)[0].fileid not in newids]
    if stray:
        bad("newly allocated pages not of a new file: %s" % stray[:20])
    m, em = v.mddf, e.mddf
    taken = len(bits) - len(ebits)
    if em["freecount"] - m["freecount"] != taken:
        bad("freecount %d, %d pages taken" % (m["freecount"], taken))
    nfiles = len(files) + len(copies)
    if m["filecount"] != em["filecount"] + nfiles:
        bad("filecount %d" % m["filecount"])
    slist = v.slist()
    uids = [v.hints(s[0])["UID"] for i, s in enumerate(slist)
            if s[0] > 0 and v.read_page(s[0])[0].fileid == (-i) & 0xFFFF]
    if len(uids) != len(set(uids)):
        bad("a UID repeats")
    # empty_file is the lowest free s-list entry, as the OS keeps it: after
    # files are deleted, one below the last used
    used_s = set(i for i, s in enumerate(slist) if s[0] != 0)
    lowest_free = min(i for i in range(max(used_s) + 2)
                      if i not in used_s)
    if m["empty_file"] != lowest_free:
        bad("empty_file %d, lowest free %d" % (m["empty_file"], lowest_free))
    print("%d files checked, %d records, depth %d, %d nodes, %d pages taken,"
          " %d errors" % (nfiles, len(recs), m["tree_depth"],
                          sum(len(n) for n in levels.values()), taken,
                          errors))
    return errors


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    sys.exit(1 if main(*sys.argv[1:]) else 0)
