import os
import subprocess
import winreg
from pathlib import Path
import psutil
import ctypes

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

def open_this_pc():
    """Open the Computer/This PC shell namespace, not just a generic Explorer window."""
    try:
        subprocess.Popen(["explorer.exe", "shell:MyComputerFolder"], shell=False)
    except OSError as error:
        return False, f"I could not open This PC: {error}"
    return True, "Opened This PC."

def open_url_in_chrome(url):
    target = ALLOWED_APPS["chrome"]
    if not Path(target).exists():
        return False, "Chrome was not found at the configured path."
    subprocess.Popen([target, url], shell=False)
    return True, f"Opened {url} in Chrome."

def installed_apps(limit=250):
    """Return launchable Windows applications registered in App Paths."""
    apps = {}
    roots = (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE)
    paths = (r"Software\Microsoft\Windows\CurrentVersion\App Paths",
             r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths")
    for root in roots:
        for path in paths:
            try:
                with winreg.OpenKey(root, path) as parent:
                    index = 0
                    while len(apps) < limit:
                        try:
                            key_name = winreg.EnumKey(parent, index); index += 1
                            with winreg.OpenKey(parent, key_name) as key:
                                executable, _ = winreg.QueryValueEx(key, None)
                            executable = str(executable).strip().strip('"')
                            if Path(executable).is_file():
                                apps.setdefault(Path(key_name).stem.lower(), executable)
                        except OSError:
                            break
            except OSError:
                continue
    for name, executable in ALLOWED_APPS.items():
        if "\\" not in executable or Path(executable).is_file():
            apps.setdefault(name, executable)
    return dict(sorted(apps.items()))

def launch_installed_app(name):
    key = name.strip().lower().removesuffix(" app")
    apps = installed_apps()
    exact = apps.get(key)
    if not exact:
        matches = [app for label, app in apps.items() if key in label]
        if len(matches) == 1:
            exact = matches[0]
    if not exact:
        return False, f"I couldn't find an installed application named '{name}'. Try 'list installed apps'."
    subprocess.Popen([exact], shell=False)
    return True, f"Launching {name}."

PROTECTED_PROCESSES = {"system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe", "dwm.exe", "explorer.exe"}

def close_app(name):
    key = name.strip().lower().removesuffix(".exe")
    if key in {item.removesuffix(".exe") for item in PROTECTED_PROCESSES}:
        return False, f"'{name}' is a protected Windows process and cannot be closed."
    matches = []
    for process in psutil.process_iter(["name", "pid"]):
        process_name = (process.info["name"] or "").lower().removesuffix(".exe")
        if process_name == key:
            matches.append(process)
    if not matches:
        return False, f"No running application named '{name}' was found."
    for process in matches:
        process.terminate()
    _, alive = psutil.wait_procs(matches, timeout=4)
    if alive:
        return False, f"{len(alive)} {name} process(es) did not close in time."
    return True, f"Closed {len(matches)} {name} process(es)."

def close_explorer_windows():
    """Close File Explorer windows without terminating the desktop Explorer process."""
    user32 = ctypes.windll.user32
    windows = []
    enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def collect(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        class_name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, class_name, len(class_name))
        if class_name.value in {"CabinetWClass", "ExploreWClass"}:
            windows.append(hwnd)
        return True

    user32.EnumWindows(enum_proc(collect), 0)
    if not windows:
        return False, "No File Explorer windows are open."
    for hwnd in windows:
        user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    return True, f"Closed {len(windows)} File Explorer window(s)."

def open_folder(path):
    p = Path(path).expanduser()
    if not p.exists():
        return False, f"Folder not found: {p}"
    os.startfile(str(p))
    return True, f"Opened {p}"
