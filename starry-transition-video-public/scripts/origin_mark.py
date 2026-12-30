"""Offline B + D source marking for public exports. No network access or user IDs."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image, ImageOps

from mark_container import CODE, attach, inspect_file

W, H = 192, 160
BITS = np.unpackbits(np.frombuffer(CODE, dtype=np.uint8)).astype(np.float32) * 2 - 1


def make_mask():
    # Deterministic signs shared with the offline reader. This is not a secret key.
    state = 0x19012027
    mask = np.empty(W * H, np.float32)
    for i in range(mask.size):
        state ^= (state << 13) & 0xffffffff
        state ^= state >> 17
        state ^= (state << 5) & 0xffffffff
        mask[i] = 1 if state & 1 else -1
    return mask.reshape(H, W)


MASK = make_mask()
SIGNAL = MASK * np.resize(BITS, MASK.shape)


def grid(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.resize(gray.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)


def mark_frame(frame):
    """Return a new 8-bit BGR array. Keep blackouts and hard white fields unchanged."""
    h, w = frame.shape[:2]
    if min(w, h) < 400:
        raise ValueError("短边至少需要 400 像素")
    lum = grid(frame)
    level = np.minimum(1., np.minimum(lum, 255 - lum) / 18.)
    delta = cv2.resize(SIGNAL * level * 2.3, (w, h), interpolation=cv2.INTER_LINEAR)
    offset = np.rint(delta).astype(np.int16)
    return cv2.add(frame, cv2.merge([offset]*3), dtype=cv2.CV_8U)


def votes(frame):
    y = grid(frame)
    kernel = np.array([[0,-.25,0],[-.25,1,-.25],[0,-.25,0]], np.float32)
    signal = cv2.filter2D(y, -1, kernel, borderType=cv2.BORDER_REPLICATE)
    return (np.clip(signal, -4, 4)*MASK).reshape(-1, len(BITS)).sum(axis=0)


def identify(frames):
    rows = [votes(f) for f in frames]
    if not rows:
        raise ValueError("没有可读帧")
    v = np.mean(rows, axis=0)
    matches = int(np.count_nonzero((v > 0) == (BITS > 0)))
    score = float(v @ BITS) / (W*H)
    hit = matches >= 72 and score >= .075
    return dict(found=hit, matched_reference=CODE.decode() if hit else None, matched_bits=matches,
                bits=len(BITS), correlation=round(score, 5), frames=len(rows))


def read_image(path):
    """Load one image, honoring orientation but not inheriting camera/location data."""
    with Image.open(path) as im:
        if im.format != FORMATS[path.suffix.lower()]:
            raise ValueError("扩展名与图片内容不符")
        if getattr(im, "n_frames", 1) != 1:
            raise ValueError("不支持动画图片")
        oriented = ImageOps.exif_transpose(im)
        return oriented, cv2.cvtColor(np.asarray(oriented.convert("RGB")), cv2.COLOR_RGB2BGR)


FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}


def write_image(src, dst):
    with src.open("rb") as stream:
        head = stream.read(32)
    if head.startswith(b"\x89PNG") and head[24] != 8:
        raise ValueError("仅支持 8 位 RGB PNG")
    original, bgr = read_image(src)
    if original.mode not in ("RGB", "RGBA") or "transparency" in original.info:
        raise ValueError("请从母版另存不透明的 RGB 公开副本")
    if original.mode == "RGBA" and original.getextrema()[3] != (255, 255):
        raise ValueError("透明图层请保持原样")
    if identify([bgr])["found"]:
        raise ValueError("已存在 B 信号，请先 check 或改用未加标记的导出稿")
    rgb = cv2.cvtColor(mark_frame(bgr), cv2.COLOR_BGR2RGB)
    options = {}
    if original.info.get("icc_profile"):
        options["icc_profile"] = original.info["icc_profile"]
    kind = FORMATS[src.suffix.lower()]
    if kind in ("PNG", "JPEG") and original.info.get("dpi"):
        options["dpi"] = original.info["dpi"]
    if kind == "JPEG":
        options.update(quality=97, subsampling=0, optimize=True)
    if kind == "WEBP":
        options.update(lossless=True, method=5)
    Image.fromarray(rgb).save(dst, format=kind, **options)


def check(path):
    """Report both layers independently. A B match is evidence, not identification."""
    path = Path(path)
    if path.suffix.lower() == ".mp4":
        from wmvideo import read_video
        frames = read_video(path)
    elif path.suffix.lower() in FORMATS:
        frames = [read_image(path)[1]]
    else:
        raise ValueError("仅支持 PNG、JPEG、WebP、MP4")
    b = identify(frames)
    d = inspect_file(path)
    ok = b["found"] and d["mark"] == CODE.decode() and d["integrity"] is True
    return {"verified": ok, "B": b, "D": d}


def finish_marked(staged, dst, *, overwrite=False):
    """Only call this on a temporary, completed B render on the destination volume."""
    attach(staged)
    report = check(staged)
    if not report["verified"]:
        raise ValueError("写入后未通过 B + D 复核，未交付该文件。请保留母版。"
                         + json.dumps(report, ensure_ascii=False))
    if overwrite:
        os.replace(staged, dst)
    elif os.name == "nt":
        staged.rename(dst)
    else:
        os.link(staged, dst)
    return report


def write(src, dst):
    src, dst = Path(src).absolute(), Path(dst).absolute()
    if not src.is_file():
        raise FileNotFoundError(src)
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(f"输出路径已占用，请换一个新文件名：{dst}")
    ext = src.suffix.lower()
    if ext not in (*FORMATS, ".mp4") or ext != dst.suffix.lower():
        raise ValueError("输入和输出扩展名须相同，支持 PNG、JPG、JPEG、WebP、MP4")
    original = inspect_file(src, verify=False)
    if original["integrity"] is False:
        raise ValueError("文件结构异常或 D 标记损坏，请核对原始导出稿")
    if original["mark"] is not None:
        raise ValueError("已存在 D 标记，请先 check，勿重复写入")
    with TemporaryDirectory(dir=dst.parent) as tmp:
        staged = Path(tmp) / ("export" + ext)
        if ext == ".mp4":
            from wmvideo import read_video, write_video
            if identify(read_video(src))["found"]:
                raise ValueError("视频已有 B 信号，请先 check 或换用原始成片")
            write_video(src, staged, mark_frame)
        else:
            write_image(src, staged)
        return finish_marked(staged, dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    w = commands.add_parser("write", help="为公开成品另存 B+D 副本，拒绝覆盖")
    w.add_argument("src", type=Path)
    w.add_argument("dst", type=Path)
    c = commands.add_parser("check", help="只读检查，两层均通过时退出码为 0")
    c.add_argument("src", type=Path)
    args = parser.parse_args()
    try:
        report = write(args.src, args.dst) if args.action == "write" else check(args.src)
    except (OSError, ValueError, RuntimeError, IndexError, cv2.error, subprocess.SubprocessError) as exc:
        print(f"处理失败：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
