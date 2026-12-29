"""Read-only diff of one permitted area on one PDF-compatible AI or PDF page.

Coordinates are preview pixels at --width, origin top left, right and bottom
exclusive. Other pages must match. Does not inspect native AI objects.
"""
import argparse
import json
import sys
from pathlib import Path


def check(before, after, board, allowed, width):
    import pymupdf
    from PIL import Image, ImageChops

    if width < 1 or width > 10000:
        raise ValueError("Choose a preview width between 1 and 10000 pixels")
    for filename in (before, after):
        with Path(filename).open("rb") as stream:
            if b"%PDF-" not in stream.read(1024):
                raise ValueError("Missing PDF compatibility data. Use matching lossless exports instead.")
    pages = []
    with pymupdf.open(before, filetype="pdf") as a, pymupdf.open(after, filetype="pdf") as b:
        if a.needs_pass or b.needs_pass:
            raise ValueError("Password-protected inputs are unsupported")
        if len(a) != len(b) or not 1 <= board <= len(a):
            raise ValueError(f"Check page count {len(a)} vs {len(b)} and target {board}")
        for n in range(1, len(a) + 1):
            p, q = a[n - 1], b[n - 1]
            if (p.rect, p.rotation, p.cropbox, p.mediabox) != (q.rect, q.rotation, q.cropbox, q.mediabox):
                raise ValueError(f"Page {n} geometry changed. Check order, size, crop and rotation")
            scale = width / p.rect.width
            if scale * p.rect.height * width > 32000000:
                raise ValueError(f"Page {n} too large. Choose a smaller preview width")
            matrix = pymupdf.Matrix(scale, scale)
            def render(page):
                pix = page.get_pixmap(matrix=matrix, colorspace=pymupdf.csRGB, alpha=True)
                return Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)

            first, second = render(p), render(q)
            w, h = first.size
            if (w, h) != second.size or w != width:
                raise ValueError(f"Unexpected render size on page {n}. Try another width")
            # Compare all channels. RGBA.getbbox() alone can miss RGB-only edits.
            diff = ImageChops.difference(first, second)
            del first, second
            mask = diff.getchannel(0)
            for channel in (1, 2, 3):
                mask = ImageChops.lighter(mask, diff.getchannel(channel))
            del diff
            count = w * h - mask.histogram()[0]
            bounds = mask.getbbox()
            if n == board:
                l, t, r, d = allowed
                if not (0 <= l < r <= w and 0 <= t < d <= h):
                    raise ValueError(f"Invalid allowed rectangle on page {board} ({w} x {h})")
                mask.paste(0, (l, t, r, d))
            pages.append(dict(board=n, size=[w, h], changed=count, bounds=bounds,
                              outside=w * h - mask.histogram()[0], outside_bounds=mask.getbbox()))
    return dict(board=board, allowed=allowed, pages=pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--board", required=True, type=int, help="1-based PDF page index")
    parser.add_argument("--allow", type=int, nargs=4, required=True, metavar=("L", "T", "R", "B"))
    parser.add_argument("--width", type=int, default=2000, help="Preview width in pixels (default 2000)")
    args = parser.parse_args()
    try:
        result = check(args.before, args.after, args.board, args.allow, args.width)
    except (ImportError, ValueError, OSError, RuntimeError, ZeroDivisionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))
    if any(page["outside"] for page in result["pages"]):
        return 1
    return 0 if result["pages"][args.board - 1]["changed"] else 3


if __name__ == "__main__":
    sys.exit(main())
