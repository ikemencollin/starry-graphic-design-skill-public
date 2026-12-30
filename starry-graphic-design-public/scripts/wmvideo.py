"""Offline marking of standard CFR H.264 MP4 exports. Requires ffmpeg and ffprobe."""
import json
import os
import subprocess as sp
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np


def _probe(path):
    return json.loads(sp.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-show_chapters", "-of", "json", str(path)
    ]))


def _check(path):
    info = _probe(path)
    streams = info["streams"]
    kinds = sorted(s["codec_type"] for s in streams)
    if kinds not in (["video"], ["audio", "video"]) or info.get("chapters"):
        raise ValueError("仅支持单视频、零或一条音轨、无额外轨道或章节的 MP4")
    v = next(s for s in streams if s["codec_type"] == "video")
    if (v["codec_name"] != "h264" or v.get("pix_fmt") != "yuv420p"
            or v.get("color_range", "tv") != "tv"
            or v.get("color_space", "bt709") not in ("bt709", "smpte170m", "bt470bg")
            or v.get("color_transfer", "bt709") not in ("bt709", "smpte170m", "iec61966-2-1")
            or v.get("color_primaries", "bt709") not in ("bt709", "smpte170m", "bt470bg")
            or v.get("field_order", "progressive") != "progressive"
            or v.get("sample_aspect_ratio", "1:1") != "1:1"
            or v.get("side_data_list") or v.get("disposition", {}).get("attached_pic")
            or any(s.get("start_pts", 0) != 0 for s in streams)):
        raise ValueError("仅支持从零开始、无旋转、方形像素的 8 位 SDR H.264 yuv420p 标准范围逐行视频")
    # Inspect actual presentation times, including out-of-order B frames.
    raw = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                           "-show_entries", "packet=pts", "-of", "csv=p=0", str(path)])
    pts = sorted(int(x.split(b",")[0]) for x in raw.splitlines() if x.strip())
    fps = Fraction(v["avg_frame_rate"])
    if not pts or fps <= 0 or len(pts) != int(v.get("nb_frames", 0)):
        raise ValueError("无法核实视频帧率与帧数")
    step = 1 / (float(fps) * float(Fraction(v["time_base"])))
    if any(abs(t - i * step) > 1 for i, t in enumerate(pts)):
        raise ValueError("暂不支持可变帧率视频，请从原工程导出恒定帧率版本")
    return v


@contextmanager
def _ffmpeg(args, **kwargs):
    with sp.Popen(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", *args], **kwargs) as proc:
        try:
            yield proc
            if proc.stdin:
                proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg 处理失败")
        finally:
            if proc.poll() is None:
                proc.kill()


def write_video(src, dst, mark):
    """Apply mark(BGR uint8) to each frame and copy any audio stream unchanged."""
    src, dst = Path(src).resolve(strict=True), Path(dst).absolute()
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(dst)
    if src.suffix.lower() != ".mp4" or dst.suffix.lower() != ".mp4":
        raise ValueError("输入和输出须为 MP4")
    v = _check(src)
    w, h, fps = v["width"], v["height"], v["avg_frame_rate"]
    matrix = v.get("color_space", "bt601")
    color = [a for k in ("color_primaries", "color_range", "color_space", "color_transfer")
             if k in v for a in ("-" + {"color_space": "colorspace", "color_transfer": "color_trc"}.get(k, k), v[k])]
    with TemporaryDirectory(dir=dst.parent) as tmp:
        out = Path(tmp) / "export.mp4"
        decode = ["-i", str(src), "-map", "0:v:0", "-fps_mode", "passthrough",
                  "-pix_fmt", "bgr24", "-f", "rawvideo", "pipe:1"]
        encode = ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-framerate", fps,
                  "-i", "pipe:0", "-i", str(src), "-map", "0:v:0", "-map", "1:a:0?",
                  "-map_metadata", "-1", "-map_metadata:s", "-1",
                  "-vf", f"scale=out_color_matrix={matrix}:out_range=tv", *color,
                  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "15", "-preset", "veryfast",
                  "-c:a", "copy", "-movflags", "+faststart", str(out)]
        with _ffmpeg(decode, stdout=sp.PIPE) as dec, _ffmpeg(encode, stdin=sp.PIPE) as enc:
            shape = (h, w, 3)
            for _ in range(int(v["nb_frames"])):
                frame = np.empty(shape, dtype=np.uint8)
                if dec.stdout.readinto(frame) != frame.nbytes:
                    raise ValueError("视频解码帧不足")
                marked = mark(frame)
                if marked.shape != shape or marked.dtype != np.uint8:
                    raise ValueError("水印回调改变了帧尺寸或数据类型")
                enc.stdin.write(np.ascontiguousarray(marked))
            if dec.stdout.read(1):
                raise ValueError("解码帧数超出记录值")
        result = _check(out)
        if any(v[k] != result[k] for k in ("width", "height", "avg_frame_rate", "nb_frames")):
            raise ValueError("导出帧数、帧率或分辨率发生变化")
        # Publish only the complete file. Both operations fail if dst already exists.
        if os.name == "nt":
            out.rename(dst)
        else:
            os.link(out, dst)


def read_video(src):
    """Return up to five representative BGR frames. No metadata is used."""
    src = Path(src).resolve(strict=True)
    with src.open("rb") as f:
        if f.read(8)[4:] != b"ftyp":
            raise ValueError("文件不是常规 MP4")
    cap = cv2.VideoCapture(str(src), cv2.CAP_FFMPEG)
    try:
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frames = []
        for i in sorted({count * k // 100 for k in (12, 32, 50, 68, 88)}):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, frame = cap.read()
            if ok:
                frames.append(frame)
        if not frames:
            raise ValueError("无法解码视频抽样帧")
        return frames
    finally:
        cap.release()
