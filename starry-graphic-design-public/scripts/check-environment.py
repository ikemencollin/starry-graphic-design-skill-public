#!/usr/bin/env python3
"""Read-only local discovery. Only test known app binaries, never run them."""
import json
import os
from pathlib import Path
import platform
import shutil

# Folder stem, Windows relative executable, macOS executable stem
APPS = {
    "Photoshop": ("Adobe Photoshop", "Photoshop.exe", "Adobe Photoshop"),
    "Illustrator": ("Adobe Illustrator", "Support Files/Contents/Windows/Illustrator.exe", "Adobe Illustrator"),
    "Premiere Pro": ("Adobe Premiere Pro", "Adobe Premiere Pro.exe", "Adobe Premiere Pro"),
}


def registered_windows_binaries(executable):
    import winreg
    key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + executable
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | view) as handle:
                    value = winreg.QueryValueEx(handle, None)[0]
                    if isinstance(value, str) and value:
                        yield Path(os.path.expandvars(value.strip('"')))
            except OSError:
                continue


def default_roots(system):
    if system == "Windows":
        return sorted({Path(os.environ[k]) / "Adobe" for k in
                       ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)") if os.environ.get(k)})
    if system == "Darwin":
        return [Path("/Applications"), Path.home() / "Applications"]
    return []


def candidates(system, app, roots):
    prefix, exe, mac = APPS[app]
    for root in roots:
        if system == "Windows":
            yield from root.glob(prefix + "*/" + exe)
        elif system == "Darwin":
            # Both /Applications/APP.app and /Applications/APP/APP.app exist.
            for folder in ("", prefix + "*/"):
                yield from root.glob(folder + prefix + "*.app/Contents/MacOS/" + mac + "*")
                yield from root.glob(folder + prefix + "*.app/Contents/MacOS/" + mac[6:] + "*")


def detect(system, roots, lookup=shutil.which, registry=None):
    result = {}
    for app, (_, exe, _) in APPS.items():
        name = Path(exe).name if system == "Windows" else app.lower().replace(" ", "")
        try:
            path = lookup(name)
            located = bool(path and Path(path).is_file())
            if not located and system == "Windows" and registry:
                located = any(p.is_file() for p in registry(name))
            if not located:
                located = any(p.is_file() for p in candidates(system, app, roots))
            result[app] = "found" if located else (
                "not_detected" if system in ("Windows", "Darwin") else "unknown")
        except OSError:
            result[app] = "unknown"
    return result


if __name__ == "__main__":
    host = platform.system()
    print(json.dumps({
        "system": host,
        "adobe": detect(host, default_roots(host), registry=registered_windows_binaries),
        "optional_tools": {t: bool(shutil.which(t)) for t in ("inkscape", "gimp", "ffmpeg", "ffprobe")},
    }, indent=2))
