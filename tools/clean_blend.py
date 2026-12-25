"""Takes this PC's folder paths out of .blend files. Needs Python 3.14 (compression.zstd).

  py -3.14 tools/clean_blend.py FILE.blend ...

Blender stores two full paths in every file it saves: its default documents folder and the place of each texture. The
texture itself is packed inside the file, so only the note of where it came from changes, to a path relative to the .blend.
Every replacement keeps its length (padded with zero bytes), so nothing else in the file moves. Changing times are kept.
"""
import os, re, sys
from compression import zstd

MAGIC = b"\x28\xb5\x2f\xfd"
HOME = re.compile(rb"[A-Za-z]:[\\/]+Users[\\/]+[^\0]{1,900}", re.I)


def unpack(data):
    return zstd.decompress(data) if data[:4] == MAGIC else data


def relative(found, folder):
    try:
        full = found.decode("utf-8")
        rel = os.path.relpath(full, folder).replace("\\", "/")
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        inside = os.path.normcase(os.path.abspath(full)).startswith(os.path.normcase(root) + os.sep)
        new = ("//" + rel).encode("utf-8") if inside else b"//"
    except (UnicodeDecodeError, ValueError):
        new = b"//"
    return new if len(new) <= len(found) else b"//"


def clean(path):
    """Returns how many paths were taken out. The file is replaced only when the result has been read back and compared."""
    raw = open(path, "rb").read()
    data = unpack(raw)
    if not data.startswith(b"BLENDER"):
        raise ValueError("%s is not a .blend file" % path)
    folder, count = os.path.dirname(os.path.abspath(path)), 0

    def swap(m):
        nonlocal count
        count += 1
        new = relative(m[0], folder)
        return new + b"\0" * (len(m[0]) - len(new))
    out = HOME.sub(swap, data)
    if not count:
        return 0
    if len(out) != len(data) or HOME.search(out):
        raise ValueError("%s: could not take the paths out safely" % path)
    packed, st, tmp = zstd.compress(out, 9), os.stat(path), path + ".tmp"
    if zstd.decompress(packed) != out:
        raise ValueError("%s: the packed file does not read back the same" % path)
    with open(tmp, "wb") as f:
        f.write(packed)
    os.utime(tmp, ns=(st.st_atime_ns, st.st_mtime_ns))
    os.replace(tmp, path)
    return count


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(clean(p), p)
