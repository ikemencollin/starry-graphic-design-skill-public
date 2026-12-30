"""Run offline from the repository root with python -B -m unittest discover -s tests."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SKILLS = sorted(ROOT.glob("starry-*-public"))
CODE = "wky4m9jsqj"


class PublicExports(unittest.TestCase):
    def run_cli(self, *args, expected=0, skill=None):
        cli = (skill or SKILLS[0]) / "scripts" / "origin_mark.py"
        proc = subprocess.run([sys.executable, "-B", cli, *args], capture_output=True)
        self.assertEqual(proc.returncode, expected, proc.stderr[-800:])
        if expected != 2:
            return json.loads(proc.stdout)

    def test_independent_installs(self):
        self.assertEqual(len(SKILLS), 3)
        for name in ("mark_container.py", "origin_mark.py", "wmvideo.py"):
            self.assertEqual(len({(s / "scripts" / name).read_bytes() for s in SKILLS}), 1)
        with TemporaryDirectory() as tmp:
            pixels = np.random.default_rng(42).integers(64, 101, (560, 800, 3), dtype=np.uint8)
            for skill, ext in zip(SKILLS, ("png", "jpg", "webp")):
                src = Path(tmp) / ("original." + ext)
                dst = Path(tmp) / ("public." + ext)
                Image.fromarray(pixels).save(src)
                original = src.read_bytes()
                self.assertFalse(self.run_cli("check", src, expected=1, skill=skill)["B"]["found"])
                self.run_cli("write", src, dst, skill=skill)
                self.assertEqual(original, src.read_bytes())
                report = self.run_cli("check", dst, skill=skill)
                self.assertTrue(report["verified"] and report["B"]["found"])
                self.assertEqual(report["D"], {"mark": CODE, "integrity": True})
                self.run_cli("write", src, dst, expected=2, skill=skill)
                self.run_cli("write", dst, Path(tmp) / ("second." + ext), expected=2, skill=skill)
                if ext == "png":
                    with Image.open(dst) as image:
                        self.assertLessEqual(np.abs(np.asarray(image, dtype=int) - pixels).max(), 2)
                        # Simulate an export that discards ancillary data.
                        picture = Path(tmp) / "picture-only.png"
                        image.save(picture)
                    result = self.run_cli("check", picture, expected=1)
                    self.assertTrue(result["B"]["found"])
                    self.assertIsNone(result["D"]["mark"])

    def test_published_examples(self):
        video = ROOT / "starry-transition-video-public/assets/aster-thread/preview.mp4"
        for example in [ROOT / "docs/aster-thread.jpg", ROOT / "docs/glass-tide.png", video]:
            self.assertTrue(self.run_cli("check", example)["verified"])
