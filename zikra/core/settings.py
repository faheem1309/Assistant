import json
import os
from pathlib import Path

DEFAULTS = {"assistant_name": "Zikra", "creator_name": "Faheem Ahmed", "creator_profile": "", "voice_enabled": True,
            "voice_commands_enabled": True, "hands_free_voice": False, "cloud_ai_enabled": False,
            "confirm_file_changes": True, "college_website": ""}

class Settings:
    def __init__(self, path="config/user.json"):
        self.path = Path(path)
        self.data = DEFAULTS.copy()
        self.load()

    def load(self):
        if self.path.exists():
            try:
                self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                pass
        return self.data

    def save(self, **values):
        self.data.update(values)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        os.replace(temporary, self.path)
