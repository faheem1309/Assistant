import os
import subprocess
from pathlib import Path

ALLOWED_APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "explorer": "explorer.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
}

def launch_app(name):
    key = name.strip().lower()
    target = ALLOWED_APPS.get(key)
    if not target:
        return False, f"Application '{name}' is not in the allow-list."
    if "\\" in target and not Path(target).exists():
        return False, f"{name} was not found at the configured path."
    subprocess.Popen([target], shell=False)
    return True, f"Launching {name}."

def open_folder(path):
    p = Path(path).expanduser()
    if not p.exists():
        return False, f"Folder not found: {p}"
    os.startfile(str(p))
    return True, f"Opened {p}"
