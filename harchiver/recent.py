"""Remembers recently used archives in ~/.harchiver_recent.json."""
import json
from pathlib import Path

FILE = Path.home() / ".harchiver_recent.json"
LIMIT = 20


def load():
    try:
        data = json.loads(FILE.read_text())
        return [p for p in map(Path, data) if p.is_file()] if isinstance(data, list) else []
    except (OSError, ValueError, TypeError):
        return []


def add(path):
    items = [str(path)] + [str(p) for p in load() if p != path]
    try:
        FILE.write_text(json.dumps(items[:LIMIT]))
    except OSError:
        pass
