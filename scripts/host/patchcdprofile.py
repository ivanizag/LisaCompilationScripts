"""Copy Workshop 3.0 diskette 1 with its ProFile driver accepting disks of up
to 500,000 blocks instead of 30,000, the change Alex Anderson made for his
base image (SOURCE/PROFILE: `if (discsize <= 9728) or (discsize > 30000)`).

usage: patchcdprofile.py IN.dc42 OUT.dc42

The driver, system.cd_Profile, is stored unpacked: its compare is the one
`cmpi.l #30000,$22(a4)` in it, 0cac 0000 7530 0022, and only the immediate
changes. The DC42 data checksum is written again.
"""
import struct
import sys

import dc42vol
import lisavol
from blankdc42 import checksum

OLD = bytes.fromhex("0cac000075300022")
NEW = bytes.fromhex("0cac0007a1200022")


def main(src, dst):
    v = dc42vol.DC42Volume(src)
    rec = None
    for _node, r in v.leaf_records():
        r = lisavol.parse_record(r)
        if r["etype"] == lisavol.FILEENTRY and \
                r["name"].lower() == "system.cd_profile":
            rec = r
    assert rec, "no system.cd_Profile"
    data = v.read_file(rec["sfile"])
    assert data.count(OLD) == 1, "the compare is not there once"
    off = data.index(OLD) + 2
    # the page of the file that holds it, and where that page is
    hint = v.slist_entry(rec["sfile"])[0]
    _size, _maxe, ents = v.smallmap(hint)
    pages = [a + j for a, n in ents for j in range(n)]
    page, inpage = divmod(off, lisavol.BLOCK)
    assert inpage + 4 <= lisavol.BLOCK
    lblock = pages[page] + v.firstblock
    pos = v.data0 + lblock * lisavol.BLOCK + inpage
    raw = v.raw
    assert raw[pos:pos + 4] == OLD[2:6]
    raw[pos:pos + 4] = NEW[2:6]
    dsize, tsize = struct.unpack_from(">II", raw, 64)
    struct.pack_into(">I", raw, 72, checksum(raw[84:84 + dsize]))
    with open(dst, "wb") as f:
        f.write(raw)
    w = dc42vol.DC42Volume(dst)
    got = w.read_file(rec["sfile"])
    assert got == data.replace(OLD, NEW)
    print("patched block", lblock, "offset", inpage)


if __name__ == "__main__":
    main(*sys.argv[1:])
