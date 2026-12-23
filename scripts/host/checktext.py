"""Checks the text step's disk against the disk it started from:

    python3 checktext.py BASE.image OUT.image EXEC_FILE

The exec file (LOS/TEXT or LOS/APPTEXT) must have copied each MSG/NAME over
NAME, and deleted and made again each file it deletes: those must be on
OUT.image with a new file number or a new creation time (the OS gives a new
file the lowest free number, which can be the one of the file deleted).
Their contents may well be the same as before, when the text is."""
import re
import sys

from lisavol import FILEENTRY, Volume, parse_record


def files(path):
    v = Volume(path)
    out = {}
    for _, rec in v.leaf_records():
        r = parse_record(rec)
        if r["etype"] == FILEENTRY:
            out[r["name"].upper()] = (r["sfile"], v, r["dtc"])
    return out


def main(base, out, exec_file):
    with open(exec_file, "rb") as f:
        text = f.read().decode("ascii")
    # in an exec file ~{ and ~} are braces of a name, { and } a comment
    name = r"((?:~[{}]|[^\r{])+)"
    copied = re.findall(r"C\{opy\}MSG/" + name, text)
    remade = [n.replace("~{", "{").replace("~}", "}")
              for n in re.findall(r"D\{elete\}" + name, text)]
    a, b = files(base), files(out)
    errors = []
    for name in copied:
        src, dst = b.get("MSG/" + name), b.get(name)
        if src is None or dst is None:
            errors.append(f"{name} or MSG/{name} is missing")
        elif src[1].read_file(src[0]) != dst[1].read_file(dst[0]):
            errors.append(f"{name} is not MSG/{name}")
    for name in remade:
        n = name.upper()
        if n not in b:
            errors.append(f"{name} was not made")
        elif n in a and (a[n][0], a[n][2]) == (b[n][0], b[n][2]):
            errors.append(f"{name} was not made again")
    for e in errors:
        print("ERROR:", e)
    print(f"{len(copied)} message files in place, {len(remade)} files made again, "
          f"{len(errors)} errors")
    return not errors


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(0 if main(*sys.argv[1:]) else 1)
