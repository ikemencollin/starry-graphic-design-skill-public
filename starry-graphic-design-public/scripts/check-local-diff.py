"""Compare two equal-sized lossless renders; box is left,top,right,bottom (exclusive)."""
import argparse
import json
import sys
from PIL import Image, ImageChops

def compare(before, after, roi):
    with Image.open(before) as a, Image.open(after) as b:
        if a.size != b.size:
            raise ValueError(f"Size mismatch {a.size} vs {b.size}")
        if a.format not in {"PNG", "TIFF", "BMP"} or b.format not in {"PNG", "TIFF", "BMP"}:
            raise ValueError("Use lossless PNG, TIFF or BMP exports")
        if a.mode not in ("RGB", "RGBA") or b.mode not in ("RGB", "RGBA"):
            raise ValueError("Only 8-bit RGB or RGBA exports are supported")
        if a.info.get("icc_profile") != b.info.get("icc_profile"):
            raise ValueError("ICC profiles differ. Re-export both in the same color space")
        w, h = a.size
        l, t, r, d = roi
        if not (0 <= l < r <= w and 0 <= t < d <= h):
            raise ValueError("Invalid allowed rectangle")
        diff = ImageChops.difference(a.convert("RGBA"), b.convert("RGBA"))
        channels = diff.split()
        changed = channels[0]
        for channel in channels[1:]:
            changed = ImageChops.lighter(changed, channel)
        total = w * h - changed.histogram()[0]
        bounds = changed.getbbox()
        changed.paste(0, tuple(roi))
        outside = w * h - changed.histogram()[0]
        return dict(size=[w, h], allowed=roi, changed=total, bounds=bounds,
                    outside=outside, outside_bounds=changed.getbbox())

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--allow", type=int, nargs=4, required=True, metavar=("L","T","R","B"))
    args = p.parse_args()
    try:
        result = compare(args.before, args.after, args.allow)
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        p.error(str(exc))
    print(json.dumps(result))
    return 1 if result["outside"] else (0 if result["changed"] else 3)

if __name__ == "__main__":
    sys.exit(main())
