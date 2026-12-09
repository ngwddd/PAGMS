import json
from pathlib import Path

from .db import ROOT

VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def build_commit():
    manifest = ROOT / "MANIFEST.json"
    if manifest.is_file():
        return json.loads(manifest.read_text(encoding="utf-8"))["commit"]
    return "Source checkout"


def run_mode():
    return "Portable Windows" if (ROOT / "runtime" / "python.exe").is_file() else "Source installation"
