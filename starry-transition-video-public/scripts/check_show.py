"""Read-only stage playback-folder check. Python 3.10+, ffmpeg and ffprobe."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return Path(path).read_text(encoding="utf-8-sig")


def run(*args):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=240)
    require(result.returncode == 0, result.stderr.decode("utf8", "replace")[-450:] or "媒体读取失败")
    return result.stdout


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def plan(cfg):
    names, reserved = {}, set()
    pending = set(cfg.get("pending", []))
    for code, artist in cfg["acts"]:
        require(re.fullmatch(r"TS[0-9]{2,}", code), f"无效编号 {code}")
        require(code not in reserved, f"重复编号 {code}")
        require(artist.strip() and not re.search(r'[<>:"/\\|?*\x00-\x1f]', artist), f"文件名需核对 {code}")
        reserved.add(code)
        if code not in pending:
            names[f"{code}-{artist}.mp4"] = code
    require(pending <= reserved, "暂缓项不在出演表")
    for key in ("loop", "still", "logo"):
        name = cfg.get(key)
        if name:
            require(Path(name).name == name and name not in names, f"文件名冲突 {name}")
            names[name] = key
    require(names and len({s.casefold() for s in names}) == len(names), "空清单或文件名冲突")
    return names


def probe(path, role, cfg, deep):
    movie = role not in ("logo", "still")
    loop = role == "loop"
    meta = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)))
    videos = [s for s in meta["streams"] if s["codec_type"] == "video"]
    audio = [s for s in meta["streams"] if s["codec_type"] == "audio"]
    require(len(videos) == 1, "视频流数量异常")
    v = videos[0]
    require([v["width"], v["height"]] == cfg["size"], "画布尺寸不符")
    result = {"role": role, "sha256": digest(path), "codec": v["codec_name"]}
    start = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "3", "-i", str(path)]
    if not movie:
        require(v["codec_name"] == "png", "请核对 PNG 格式")
        if role == "logo":
            alpha = run(*start, "-vf", "alphaextract", "-frames:v", "1", "-pix_fmt", "gray",
                        "-f", "rawvideo", "pipe:1")
            require(alpha and min(alpha) == 0 and max(alpha) > 0, "Logo 缺少有效透明区域或图案为空")
        else:
            run(*start, "-frames:v", "1", "-f", "null", "-")
        return result

    fps = Fraction(str(cfg["fps"]))
    frames = cfg["loop_frames" if loop else "frames"]
    require(fps > 0 and isinstance(frames, int) and frames > 0, "无效帧率或长度")
    require(Fraction(v["avg_frame_rate"]) == fps, "平均帧率不符")
    require(v["codec_name"] == cfg.get("codec", "h264"), "视频编码不符")
    if cfg.get("pixel_format"):
        require(v.get("pix_fmt") == cfg["pixel_format"], "像素格式不符")
    result.update(frames=frames, fps=str(fps))
    duration = frames / float(fps)
    if "nb_frames" in v:
        require(int(v["nb_frames"]) == frames, "容器报告帧数不符")
    else:
        require(deep, "帧数未标注，请用 --decode 实测")
    require(abs(float(v["duration"]) - duration) < 0.51 / float(fps), "视频时长不符")
    sound = cfg.get("loop_audio" if loop else "audio", "silent" if loop else "any")
    require(sound in ("silent", "same", "required", "any"), "音轨条件无法识别")
    if sound == "silent":
        require(not audio, "要求无音轨")
    elif sound in ("same", "required"):
        require(len(audio) == 1, "要求单条音轨")
    if audio:
        a = audio[0]
        gap = float(a["start_time"]) - float(v["start_time"])
        result["audio_start_delta_ms"] = round(1000 * gap, 3)
        if cfg.get("audio_start_tolerance_ms") is not None:
            require(abs(gap * 1000) <= cfg["audio_start_tolerance_ms"], "音视频流起点偏差超限")
        if sound == "same":
            result["audio_hash"] = run(*start, "-map", "0:a:0", "-c", "copy", "-f", "hash",
                                       "-hash", "sha256", "pipe:1").decode().strip()
    if not deep:
        return result
    # Emit only tiny grayscale frames for measurements. Discard decoded audio.
    args = [*start, "-map", "0:v:0", "-filter_threads", "2", "-vf", "scale=96:54:flags=area",
            "-fps_mode", "passthrough", "-pix_fmt", "gray", "-threads", "1", "-f", "rawvideo", "pipe:1"]
    if audio:
        args += ["-map", "0:a", "-f", "null", "-"]
    data = run(*args)
    n = 96 * 54
    require(len(data) == frames * n, "实解帧数不符")
    def frame(i):
        return data[i*n:(i+1)*n]
    if loop:
        def distance(a, b):
            return sum(abs(x-y) for x, y in zip(a, b)) / n
        result["seam_mae"] = round(distance(frame(0), frame(frames-1)), 3)
        result["max_step_mae"] = round(max((distance(frame(i-1), frame(i))
                                             for i in range(1, frames)), default=0), 3)
    else:
        if "hold_frame" in cfg:
            f = cfg["hold_frame"]
            require(0 <= f < frames, "抽查帧越界")
            sample = frame(f)
            roi = b"".join(sample[y*96+28:y*96+68] for y in range(14, 38))
            result["center_hash"] = hashlib.sha256(roi).hexdigest()
        if cfg.get("black_tail_min", 0):
            count = 0
            for i in reversed(range(frames)):
                if sum(frame(i)) / n >= cfg.get("black_threshold", 4):
                    break
                count += 1
            require(cfg["black_tail_min"] <= count < frames, "落黑不足或全片黑场")
            result["black_tail"] = count
    return result


def audit(root, cfg, deep, previous=None, replace=()):
    root = root.resolve(strict=True)
    expected = plan(cfg)
    present = {p.name for p in root.iterdir() if p.name not in ("desktop.ini", "Thumbs.db", ".DS_Store")}
    errors = [f"缺少 {n}" for n in sorted(expected.keys()-present)]
    errors += [f"多出 {n}" for n in sorted(present-expected.keys())]
    files, audio, holds = {}, {}, {}
    notes = []
    for name, role in expected.items():
        if name not in present:
            continue
        p = root/name
        try:
            require(p.is_file() and p.resolve().parent == root, "实际文件不在本层")
            info = files[name] = probe(p, role, cfg, deep)
            if role.startswith("TS"):
                if "audio_hash" in info:
                    audio[role] = info["audio_hash"]
                if "center_hash" in info:
                    other = holds.setdefault(info["center_hash"], role)
                    if other != role:
                        notes.append(f"{other} 与 {role} 落版中心完全相同，人工核对公式照")
        except (ValueError, OSError, KeyError, TypeError, ZeroDivisionError, subprocess.TimeoutExpired) as exc:
            errors.append(f"{name} · {exc}")
    if len(set(audio.values())) > 1:
        errors.append("转场音频包不一致")
    if previous is not None:
        require(previous.get("ok") and previous.get("files"), "基线应为已通过的同规格报告")
        prior = previous["files"]
        require(set(replace) <= set(expected.values()) | {v["role"] for v in prior.values()}, "允许改动的编号无效")
        for name in sorted(files.keys() | prior.keys()):
            old, new = prior.get(name, {}), files.get(name, {})
            if old.get("role") in replace or new.get("role") in replace:
                continue
            if old.get("sha256") != new.get("sha256"):
                errors.append(f"未授权的增删或变化 {name}")
    return dict(ok=not errors, decoded=deep, pending=cfg.get("pending", []), files=files,
                errors=errors, review=notes)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("--decode", action="store_true")
    p.add_argument("--baseline", type=Path)
    p.add_argument("--replace", nargs="+", default=[])
    a = p.parse_args()
    if a.replace and not a.baseline:
        p.error("--replace 需同时提供 --baseline")
    try:
        for tool in ("ffprobe", "ffmpeg"):
            require(shutil.which(tool), f"未找到 {tool}")
        report = audit(a.folder, json.loads(load(a.manifest)), a.decode,
                       json.loads(load(a.baseline)) if a.baseline else None, a.replace)
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        p.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
