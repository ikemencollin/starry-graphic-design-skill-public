"""Portable discovery tests. No Adobe installation or subprocess needed."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

root = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("probe", root / "starry-graphic-design-public/scripts/check-environment.py")
probe = module_from_spec(spec)
spec.loader.exec_module(probe)


class EnvironmentTests(unittest.TestCase):
    def run_case(self, os_name, files=(), **options):
        with TemporaryDirectory() as tmp:
            for relative in files:
                path = Path(tmp) / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            return probe.detect(os_name, [Path(tmp)], lookup=lambda _: None, **options)

    def test_windows(self):
        apps = self.run_case("Windows", [
            "Adobe Illustrator 2026/Support Files/Contents/Windows/Illustrator.exe",
            "Adobe Premiere Pro 2026/Adobe Premiere Pro.exe",
            "Adobe Photoshop 2026/PhotoshopPrefsManager.exe",
        ])
        self.assertEqual(apps, {"Photoshop": "not_detected", "Illustrator": "found", "Premiere Pro": "found"})

    def test_no_adobe(self):
        self.assertEqual(set(self.run_case("Windows").values()), {"not_detected"})

    def test_macos(self):
        apps = self.run_case("Darwin", [
            "Adobe Photoshop 2026/Adobe Photoshop 2026.app/Contents/MacOS/Adobe Photoshop 2026",
            "Adobe Illustrator.app/Contents/MacOS/Adobe Illustrator",
        ])
        self.assertEqual(apps, {"Photoshop": "found", "Illustrator": "found", "Premiere Pro": "not_detected"})

    def test_other_system(self):
        self.assertEqual(set(self.run_case("Linux").values()), {"unknown"})

    def test_access_denied(self):
        def denied(_):
            raise PermissionError()
        self.assertEqual(set(self.run_case("Windows", registry=denied).values()), {"unknown"})

    def test_registry(self):
        with TemporaryDirectory() as tmp:
            app = Path(tmp, "Photoshop.exe")
            app.touch()
            results = self.run_case("Windows", registry=lambda exe: [app.parent / exe])
            self.assertEqual(results["Photoshop"], "found")
            self.assertEqual(results["Illustrator"], "not_detected")


if __name__ == "__main__":
    unittest.main()
