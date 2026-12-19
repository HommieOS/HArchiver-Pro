"""Saves window size, open tabs and view options in ~/.harchiver_settings.json."""
import json, os
from pathlib import Path

FILE = Path.home() / ".harchiver_settings.json"


def load():
    try:
        data = json.loads(FILE.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(data):
    tmp = FILE.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(data, indent=2))
        os.replace(tmp, FILE)
    except OSError:
        pass
