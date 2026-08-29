from pathlib import Path
from datetime import datetime
import json
from threading import Lock

class AuditLogger:
    def __init__(self, path="logs/audit.jsonl", max_bytes=2_000_000):
        self.path = Path(path)
        self.max_bytes = max_bytes
        self._lock = Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event, **data):
        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "event": event,
            **data,
        }
        with self._lock:
            if self.path.exists() and self.path.stat().st_size >= self.max_bytes:
                archive = self.path.with_suffix(".previous.jsonl")
                archive.unlink(missing_ok=True)
                self.path.replace(archive)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
