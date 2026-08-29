from pathlib import Path
import os

def downloads_dir():
    return Path(os.environ.get("USERPROFILE", "~")) / "Downloads"

def list_downloads(limit=50):
    folder = downloads_dir()
    if not folder.exists():
        return []
    items = sorted(folder.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    return [p.name for p in items[:limit]]

def find_files(extension=None, root=None, limit=50):
    root = Path(root or os.environ.get("USERPROFILE", "~")).expanduser()
    if not root.exists():
        return []
    ext = extension.lower().lstrip(".") if extension else None
    results = []
    for p in root.rglob("*"):
        if len(results) >= limit:
            break
        try:
            if p.is_file() and (not ext or p.suffix.lower().lstrip(".") == ext):
                results.append(str(p))
        except (PermissionError, OSError):
            continue
    return results

def create_folder(name, base=None):
    base = Path(base or (Path(os.environ.get("USERPROFILE", "~")) / "Documents")).expanduser()
    target = base / name
    target.mkdir(parents=True, exist_ok=True)
    return str(target)

def college_timetables_dir():
    return Path(os.environ.get("USERPROFILE", "~")).expanduser() / "Documents" / "College" / "Timetables"
