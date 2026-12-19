"""Harchiver Pro core: file operations with no interface code, so any front end can use them."""
import hashlib, os, shutil, subprocess, tarfile, zipfile
from pathlib import Path

TRASH = Path.home() / ".harchiver_trash"


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def unique(path):
    """Return a name that does not exist yet, so nothing is ever overwritten."""
    out, i = path, 1
    while os.path.lexists(out):
        out = path.with_name(f"{path.stem} ({i}){path.suffix}")
        i += 1
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def walk_files(root):
    for base, _, names in os.walk(root):
        for name in names:
            p = Path(base, name)
            if p.is_file() and not p.is_symlink():
                yield p


def transfer(src, folder, move, log):
    if src.is_dir() and not src.is_symlink():
        if folder.resolve().is_relative_to(src.resolve()):
            raise ValueError(f"Cannot put '{src.name}' inside itself")
    if move and src.parent == folder:
        return
    dst = unique(folder / src.name)
    if move:
        shutil.move(str(src), str(dst))
        log.append(("move", src, dst))
        return
    log.append(("made", None, dst))
    if src.is_dir() and not src.is_symlink():
        shutil.copytree(src, dst, symlinks=True)
    else:
        shutil.copy2(src, dst, follow_symlinks=False)


def trash(path, log=None):
    TRASH.mkdir(exist_ok=True)
    dst = unique(TRASH / path.name)
    shutil.move(str(path), str(dst))
    if log is not None:
        log.append(("move", path, dst))


def undo_steps(steps):
    """Reverse one action. Steps that fail stay in the list for another try."""
    while steps:
        kind, old, new = steps[-1]
        if kind == "move":
            if os.path.lexists(old):
                raise FileExistsError(f"Cannot restore, '{old}' already exists")
            shutil.move(str(new), str(old))
        elif os.path.lexists(new):
            trash(new)
        steps.pop()


def compress(items, out, log):
    kind = out.suffix.lower()
    if kind == ".rar":
        tool = shutil.which("rar")
        if not tool:
            raise RuntimeError("Creating RAR needs the WinRAR 'rar' command on PATH")
        log.append(("made", None, out))
        subprocess.run([tool, "a", "-ep1", "--", str(out), *map(str, items)],
                       check=True, capture_output=True)
    elif kind == ".7z":
        import py7zr
        log.append(("made", None, out))
        with py7zr.SevenZipFile(out, "w") as z:
            for item in items:
                add = z.writeall if item.is_dir() else z.write
                add(item, item.name)
    elif kind == ".zip":
        log.append(("made", None, out))
        with zipfile.ZipFile(out, "x", zipfile.ZIP_DEFLATED) as z:
            for item in items:
                for f in walk_files(item) if item.is_dir() else [item]:
                    if f != out:
                        z.write(f, f.relative_to(item.parent))
    else:
        raise ValueError("Name the archive .zip, .7z or .rar")


def extract(archive, folder, log):
    dest = unique(folder / archive.stem)
    kind = archive.suffix.lower()
    log.append(("made", None, dest))
    if kind == ".7z":
        import py7zr
        with py7zr.SevenZipFile(archive) as z:
            z.extractall(dest)
    elif kind == ".rar":
        import rarfile
        with rarfile.RarFile(archive) as r:
            r.extractall(dest)
    elif zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            z.extractall(dest)
    elif not hasattr(tarfile, "data_filter"):
        raise RuntimeError("Update Python to extract TAR files safely")
    else:
        with tarfile.open(archive) as t:
            t.extractall(dest, filter="data")


def find_duplicates(root):
    """Return files under root whose content is identical (same size, then SHA-256)."""
    sizes, hashes = {}, {}
    for p in walk_files(root):
        sizes.setdefault(p.stat().st_size, []).append(p)
    for group in sizes.values():
        if len(group) > 1:
            for p in group:
                try:
                    hashes.setdefault(sha256(p), []).append(p)
                except OSError:
                    pass
    return [p for g in hashes.values() if len(g) > 1 for p in g]


def bulk_names(items, pattern):
    """Return the new path for each item. {name} is the old name, {n} a counter."""
    try:
        new = [p.with_name(pattern.format(name=p.stem, n=i) + p.suffix)
               for i, p in enumerate(items, 1)]
    except (KeyError, IndexError, ValueError) as err:
        raise ValueError(f"Bad pattern: {err}")
    if len(set(new)) < len(new) or any(os.path.lexists(n) for n in new):
        raise ValueError("Names would clash")
    return new


ARCHIVE_SUFFIXES = {".zip", ".7z", ".rar", ".tar", ".tgz", ".gz", ".bz2", ".xz"}
MAX_LISTED = 20000


def is_archive(path):
    return path.suffix.lower() in ARCHIVE_SUFFIXES


def _members(path):
    """Raw (name, size, is_dir) rows exactly as the archive stores them."""
    kind = path.suffix.lower()
    if kind == ".7z":
        import py7zr
        with py7zr.SevenZipFile(path) as z:
            return [(i.filename, i.uncompressed, i.is_directory) for i in z.list()]
    if kind == ".rar":
        import rarfile
        with rarfile.RarFile(path) as r:
            return [(i.filename, i.file_size, i.is_dir()) for i in r.infolist()]
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            return [(i.filename, i.file_size, i.is_dir()) for i in z.infolist()]
    with tarfile.open(path) as t:
        return [(m.name, m.size, m.isdir()) for m in t if m.isfile() or m.isdir()]


def list_archive(path):
    """Members for display, with names cleaned up. Capped at MAX_LISTED rows."""
    rows = _members(path)[:MAX_LISTED]
    return [(n.replace("\\", "/").rstrip("/"), size, d) for n, size, d in rows]


def extract_some(path, names, folder, log):
    """Extract the chosen members (everything when names is empty) into a new folder."""
    keep = []
    for raw, _, _ in _members(path):
        n = raw.replace("\\", "/")
        if not names or any(n.rstrip("/") == s or n.startswith(s + "/") for s in names):
            if n.startswith("/") or ".." in n.split("/") or (len(n) > 1 and n[1] == ":"):
                raise ValueError(f"Unsafe path in archive: {raw}")
            keep.append(raw)
    if not keep:
        raise ValueError("Nothing to extract")
    dest = unique(folder / path.stem)
    log.append(("made", None, dest))
    kind = path.suffix.lower()
    if kind == ".7z":
        import py7zr
        with py7zr.SevenZipFile(path) as z:
            z.extract(path=dest, targets=keep if names else None)
    elif kind == ".rar":
        import rarfile
        with rarfile.RarFile(path) as r:
            for n in keep:
                r.extract(n, dest)
    elif zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for n in keep:
                z.extract(n, dest)
    elif not hasattr(tarfile, "data_filter"):
        raise RuntimeError("Update Python to extract TAR files safely")
    else:
        with tarfile.open(path) as t:
            for n in keep:
                t.extract(n, dest, filter="data")
