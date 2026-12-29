"""Compare a rendered announcement with the unretimed cue in its timeline."""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np

RATE = 48000


def read_audio(path, limit):
    data = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path.resolve()),
        "-map", "0:a:0", "-t", str(limit), "-ar", str(RATE),
        "-ac", "1", "-f", "f32le", "pipe:1"
    ])
    return np.frombuffer(data, "<f4").astype(float)


def check_window(video, cue, start, index, n, radius):
    pos = start + index
    lo = max(0, pos - radius)
    hi = min(video.size, pos + n + radius)
    ref = cue[index:index+n].copy()
    ref -= ref.mean()
    buf = video[lo:hi]
    result = {"cue_s": round(index / RATE, 3)}
    if buf.size < n or np.mean(ref**2) < 1e-8:
        return dict(result, status="short_or_silent")
    # Linear correlation for complete windows, normalized by their local energy.
    size = 1 << (int(buf.size + n - 1) - 1).bit_length()
    conv = np.fft.irfft(np.fft.rfft(buf, size)*np.fft.rfft(ref[::-1], size), size)
    def moving_sum(x):
        cs = np.cumsum(np.r_[0., x])
        return cs[n:] - cs[:-n]
    energy = moving_sum(buf**2) - moving_sum(buf)**2/n
    score = conv[n-1:buf.size] / np.sqrt(np.maximum(energy, 1e-12) * np.dot(ref, ref))
    best = int(score.argmax())
    delta = lo + best - pos
    rivals = score[np.abs(np.arange(score.size)-best) > int(.005*RATE)]
    clear = rivals.size == 0 or score[best] - rivals.max() >= .04
    ok = score[best] >= .75 and clear and abs(delta) < radius
    return dict(result, lag_samples=delta, lag_ms=round(1000*delta/RATE, 3),
                correlation=round(float(score[best]), 4), status="ok" if ok else "review")


def main():
    ap = argparse.ArgumentParser(description="Read-only comparison. Positive lag means audio arrives late.")
    ap.add_argument("video", type=Path)
    ap.add_argument("cue", type=Path, help="Exact trimmed audio file used in the edit")
    ap.add_argument("--start", required=True, type=float, help="Expected cue start in seconds")
    ap.add_argument("--search-ms", type=int, default=200)
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        ap.error("ffmpeg must be on PATH")
    if not math.isfinite(args.start) or args.start < 0 or not 1 <= args.search_ms <= 3000:
        ap.error("Use a non-negative start and search range from 1 to 3000 ms")
    if not all(x.is_file() for x in (args.video, args.cue)):
        ap.error("Expected two local files")
    cue = read_audio(args.cue, 181)
    if not RATE <= cue.size <= 180*RATE:
        ap.error("Pass a trimmed cue between 1 and 180 seconds")
    radius = round(RATE*args.search_ms/1000)
    video = read_audio(args.video, args.start + (cue.size+radius)/RATE + .1)
    n = min(RATE, cue.size//3)
    positions = np.linspace(0, cue.size-n, 3).round().astype(int)
    rows = [check_window(video, cue, round(args.start*RATE), int(i), n, radius) for i in positions]
    lags = [r['lag_samples'] for r in rows if r['status']=='ok']
    stable = len(lags)==3 and max(lags)-min(lags)<=48
    print(json.dumps({"sample_rate":RATE, "windows":rows, "consistent":stable,
                      "lag_ms":round(float(np.median(lags))*1000/RATE, 3) if stable else None},
                     indent=2))


if __name__ == "__main__":
    main()
