"""STARRY public file marker. No network, user identifiers or changes to image/track data.

The digest covers bytes before the D layer. This is a consistency check, not a
signature. Call attach only on a freshly rendered, disposable output.
"""
import hashlib
import os
import struct
import tempfile
import zlib
from pathlib import Path

CODE = b"wky4m9jsqj"
_HEADER = b"STARRY\0\x01\x0a"
_UUID = bytes.fromhex("847f730ba03d407e9790ec4bcb6df7aa")
_PNG = b"\x89PNG\r\n\x1a\n"


def _check(ok):
    if not ok:
        raise ValueError("Malformed, unsupported or duplicate container marker")


def _read(f, offset, length):
    f.seek(offset)
    data = f.read(length)
    _check(len(data) == length)
    return data


def _copy(f, start, stop, consume):
    f.seek(start)
    left = stop - start
    while left:
        block = f.read(min(left, 1 << 20))
        _check(block)
        consume(block)
        left -= len(block)


def _scan(f):
    """Return format, insertion point, file size and any existing marker."""
    size = f.seek(0, os.SEEK_END)
    head = _read(f, 0, 12)
    hit = None

    def record(start, end, data):
        nonlocal hit
        _check(hit is None and len(data) == 51 and data.startswith(_HEADER))
        _check(all(32 <= c < 127 for c in data[9:19]))
        hit = (start, end, data)

    if head.startswith(_PNG):
        pos, seen = 8, set()
        while pos < size:
            n, tag = struct.unpack(">I4s", _read(f, pos, 8))
            end = pos + n + 12
            _check(end <= size and n < 2**31)
            if pos == 8:
                _check(tag == b"IHDR" and n == 13)
            if tag == b"stWM":
                _check(n == 51)
                data = _read(f, pos + 8, n)
                _check(_read(f, end-4, 4) == struct.pack(">I", zlib.crc32(tag + data)))
                record(pos, end, data)
            if tag == b"IEND":
                _check(n == 0 and end == size)
            seen.add(tag)
            pos = end
        _check({b"IDAT", b"IEND"} <= seen)
        return "png", 33, size, hit

    if head.startswith(b"\xff\xd8"):
        _check(_read(f, size-2, 2) == b"\xff\xd9")
        pos = insert = 2
        while True:
            marker, n = struct.unpack(">HH", _read(f, pos, 4))
            end = pos + 2 + n
            _check(0xff01 <= marker < 0xffff and n >= 2 and end <= size-2)
            if marker == 0xffda:  # Start of scan
                break
            if marker == 0xffef and n >= 9 and _read(f, pos+4, 7) == b"STARRY\0":
                _check(n == 53)
                record(pos, end, _read(f, pos+4, 51))
            if 0xffe0 <= marker <= 0xffef and pos == insert:
                insert = end
            pos = end
        return "jpg", insert, size, hit

    if head[:4] == b"RIFF" and head[8:] == b"WEBP":
        _check(int.from_bytes(head[4:8], "little") == size-8)
        pos, image = 12, False
        while pos < size:
            tag, n = struct.unpack("<4sI", _read(f, pos, 8))
            end = pos + 8 + n + (n & 1)
            _check(end <= size)
            image |= tag in (b"VP8 ", b"VP8L", b"ANMF")
            if tag == b"STWM":
                _check(n == 51 and _read(f, end-1, 1) == b"\0")
                record(pos, end, _read(f, pos+8, n))
            pos = end
        _check(image)
        return "webp", size, size, hit

    if head[4:8] == b"ftyp":
        pos, seen = 0, set()
        while pos < size:
            n, tag = struct.unpack(">I4s", _read(f, pos, 8))
            base = pos+8
            if n == 1:
                n = int.from_bytes(_read(f, base, 8), "big")
                base += 8
            end = pos+n
            _check(base <= end <= size)  # Size zero uses EOF and cannot be appended to.
            if tag == b"uuid":
                _check(end >= base+16)
                if _read(f, base, 16) == _UUID:
                    _check(end == base+67)
                    record(pos, end, _read(f, base+16, 51))
            seen.add(tag)
            pos = end
        _check({b"moov", b"mdat"} <= seen)
        return "mp4", size, size, hit
    raise ValueError("Expected PNG, JPEG, WebP or MP4")


def _prefix(f, fmt, stop, total, consume):
    offset = 0
    if fmt == "webp":
        _check(8 <= total <= 0xffffffff + 8)
        consume(b"RIFF" + struct.pack("<I", total-8))
        offset = 8
    _copy(f, offset, stop, consume)


def inspect_file(path, verify=True):
    """Inspect the file layer. integrity=None denotes absent or unchecked."""
    with open(path, "rb") as f:
        try:
            fmt, _, size, hit = _scan(f)
        except ValueError as exc:
            return dict(mark=None, integrity=False, error=str(exc))
        if hit is None:
            return dict(mark=None, integrity=None)
        start, end, data = hit
        ok = None
        if verify:
            h = hashlib.sha256()
            _prefix(f, fmt, start, size-(end-start), h.update)
            _copy(f, end, size, h.update)
            ok = h.digest() == data[19:]
        return dict(mark=data[9:19].decode("ascii"), integrity=ok)


def _encode(fmt, data):
    if fmt == "png":
        chunk = b"stWM" + data
        return struct.pack(">I", len(data)) + chunk + struct.pack(">I", zlib.crc32(chunk))
    if fmt == "jpg":
        return struct.pack(">HH", 0xffef, len(data)+2) + data
    if fmt == "webp":
        return struct.pack("<4sI", b"STWM", len(data)) + data + b"\0"
    return struct.pack(">I4s", len(data)+24, b"uuid") + _UUID + data


def attach(path):
    """Atomically mark a temporary export. Never pass an original or master."""
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular temporary file")
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        marked = Path(folder) / "staged"
        with path.open("rb") as f:
            fmt, pos, size, hit = _scan(f)
            if hit is not None:
                raise ValueError("File already marked")
            h = hashlib.sha256()
            _copy(f, 0, size, h.update)
            tag = _encode(fmt, _HEADER + CODE + h.digest())
            with marked.open("xb") as out:
                _prefix(f, fmt, pos, size+len(tag), out.write)
                out.write(tag)
                _copy(f, pos, size, out.write)
        report = inspect_file(marked)
        _check(report["integrity"] is True and report["mark"] == CODE.decode("ascii"))
        os.replace(marked, path)
    return report
