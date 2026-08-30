import re
from dataclasses import dataclass
from datetime import datetime

from .logger import AuditLogger
from .permissions import PermissionManager, Risk
from .settings import Settings
from ..tools.system_tools import get_system_status
from ..tools.windows_tools import launch_app, open_this_pc, open_url_in_chrome, installed_apps, launch_installed_app, close_app, close_explorer_windows
from ..tools.filesystem_tools import list_downloads, find_files, create_folder, college_timetables_dir
from ..tools.browser_tools import find_timetable_pdf, download_pdf, normalise_public_url

@dataclass
class TaskUpdate:
    title: str
    state: str
    step: int = 0
    total: int = 0
    detail: str = ""
    tool: str = ""

class ZikraOrchestrator:
    def __init__(self):
        self.logger = AuditLogger()
        self.settings = Settings()
        self.permissions = PermissionManager(self.settings.data)

    def _emit(self, callback, **values):
        if callback:
            callback(TaskUpdate(**values))

    def _timetable_plan(self, raw, confirmed, callback):
        steps = ["Understand request", "Create plan", "Check permissions", "Open Chrome", "Navigate to college website", "Find latest timetable PDF", "Download and organise file", "Verify and report"]
        self.logger.write("plan_created", command=raw, steps=steps)
        for index, step in enumerate(steps[:3], 1):
            self._emit(callback, title=step, state="completed", step=index, total=len(steps), detail=step)
        site = self.settings.data.get("college_website", "").strip()
        if not site:
            self._emit(callback, title="College website required", state="waiting", step=4, total=len(steps), detail="Add your college website in Settings before running this task.")
            return "I created the timetable plan. Add your college website in Settings, then run the command again."
        if self.settings.data.get("confirm_file_changes", True) and not confirmed:
            self._emit(callback, title="Permission required", state="confirmation", step=3, total=len(steps), detail=self.permissions.explanation(Risk.ORANGE), tool="browser/download")
            return "CONFIRM: I will open Chrome, download a timetable PDF, and place it in Documents/College/Timetables."
        try:
            site = normalise_public_url(site)
        except ValueError as error:
            self._emit(callback, title="Invalid college website", state="failed", step=4, total=len(steps), detail=str(error))
            return str(error)
        self._emit(callback, title="Open Chrome", state="running", step=4, total=len(steps), tool="open_url_in_chrome")
        ok, message = open_url_in_chrome(site)
        if not ok:
            self._emit(callback, title="Open Chrome", state="failed", step=4, total=len(steps), detail=message, tool="launch_app")
            return message
        self._emit(callback, title="Open Chrome", state="completed", step=4, total=len(steps), detail=message, tool="open_url_in_chrome")
        self._emit(callback, title="Navigate to college website", state="completed", step=5, total=len(steps), detail=site, tool="browser")
        self._emit(callback, title="Find latest timetable PDF", state="running", step=6, total=len(steps), detail="Searching public pages on the configured website.", tool="find_timetable_pdf")
        try:
            pdf_url = find_timetable_pdf(site)
        except Exception as error:
            self._emit(callback, title="Find latest timetable PDF", state="failed", step=6, total=len(steps), detail=str(error), tool="find_timetable_pdf")
            return f"I couldn't search the college website: {error}"
        if not pdf_url:
            message = "I couldn't find a timetable PDF on the public pages I checked. You can update the college URL and try again."
            self._emit(callback, title="Find latest timetable PDF", state="failed", step=6, total=len(steps), detail=message, tool="find_timetable_pdf")
            return message
        self._emit(callback, title="Find latest timetable PDF", state="completed", step=6, total=len(steps), detail=pdf_url, tool="find_timetable_pdf")
        destination = college_timetables_dir()
        self._emit(callback, title="Download and organise file", state="running", step=7, total=len(steps), detail=str(destination), tool="download_pdf")
        try:
            saved_path, size = download_pdf(pdf_url, destination)
        except Exception as error:
            self._emit(callback, title="Download and organise file", state="failed", step=7, total=len(steps), detail=str(error), tool="download_pdf")
            return f"I found a PDF but could not download it safely: {error}"
        self._emit(callback, title="Download and organise file", state="completed", step=7, total=len(steps), detail=saved_path, tool="download_pdf")
        self._emit(callback, title="Verify and report", state="completed", step=8, total=len(steps), detail=f"Verified PDF ({size:,} bytes).", tool="verify_pdf")
        self.logger.write("task_complete", command=raw, source=pdf_url, saved_path=saved_path, bytes=size)
        return f"Finished. I downloaded and verified the timetable PDF: {saved_path}"

    def execute(self, text, confirmed=False, on_update=None):
        raw = text.strip()
        # Speech recognition commonly adds punctuation and contractions. Normalise
        # those before routing so natural requests work reliably.
        q = re.sub(r"[^a-z0-9\s]", " ", raw.lower().replace("'s", " is"))
        q = re.sub(r"\s+", " ", q).strip()
        self.logger.write("command_received", command=raw)
        self._emit(on_update, title="Understanding request", state="running", step=1, total=1, detail=raw)
        if "timetable" in q or ("download" in q and "college" in q):
            return self._timetable_plan(raw, confirmed, on_update)
        if "date" in q and re.search(r"\btime\b", q):
            msg = datetime.now().strftime("Today is %A, %d %B %Y. The time is %I:%M %p.")
            self._emit(on_update, title="Date and time", state="completed", step=1, total=1, detail=msg, tool="clock")
            return msg
        if "date" in q or "what day" in q:
            msg = datetime.now().strftime("Today is %A, %d %B %Y.")
            self._emit(on_update, title="Date", state="completed", step=1, total=1, detail=msg, tool="clock")
            return msg
        if re.search(r"\btime\b", q):
            msg = datetime.now().strftime("The time is %I:%M %p.")
            self._emit(on_update, title="Time", state="completed", step=1, total=1, detail=msg, tool="clock")
            return msg
        if any(phrase in q for phrase in ("who created you", "about your creator", "who is your creator", "tell me about your creator", "who made you", "tell me about faheem", "about me")):
            creator = self.settings.data.get("creator_name", "").strip()
            profile = self.settings.data.get("creator_profile", "").strip()
            msg = f"My creator is {creator}. {profile}" if creator and profile else (f"My creator is {creator}." if creator else "My creator has not been configured yet. Add a name in Settings and Permissions.")
            self._emit(on_update, title="Creator profile", state="completed", step=1, total=1, detail=msg, tool="settings")
            return msg
        if q in {"list installed apps", "show installed apps", "list applications", "show applications"}:
            apps = list(installed_apps())
            msg = "Installed launchable apps:\n" + "\n".join(f"- {name}" for name in apps[:100]) if apps else "I could not find registered launchable applications."
            self._emit(on_update, title="List installed apps", state="completed", step=1, total=1, detail=f"Found {len(apps)} apps.", tool="installed_apps")
            return msg
        close_match = re.match(r"(?:close|quit|exit)\s+(.+)$", q)
        if close_match:
            app = close_match.group(1).strip()
            if app in {"this pc", "file explorer", "explorer window", "explorer windows"}:
                if not confirmed:
                    self._emit(on_update, title="Close File Explorer", state="confirmation", step=1, total=1, detail="This closes open File Explorer windows, not the Windows desktop.", tool="close_explorer_windows")
                    return "CONFIRM: Close all open File Explorer windows?"
                ok, msg = close_explorer_windows()
                self.logger.write("tool_result", tool="close_explorer_windows", success=ok)
                self._emit(on_update, title="Close File Explorer", state="completed" if ok else "failed", step=1, total=1, detail=msg, tool="close_explorer_windows")
                return msg
            if not confirmed:
                self._emit(on_update, title=f"Close {app}", state="confirmation", step=1, total=1, detail="Closing an app can discard unsaved work.", tool="close_app")
                return f"CONFIRM: Close all running {app} processes? Unsaved work may be lost."
            ok, msg = close_app(app)
            self.logger.write("tool_result", tool="close_app", app=app, success=ok)
            self._emit(on_update, title=f"Close {app}", state="completed" if ok else "failed", step=1, total=1, detail=msg, tool="close_app")
            return msg
        if any(x in q for x in ["system status", "system health", "cpu usage", "ram usage", "computer status"]):
            s = get_system_status()
            msg = f"CPU {s['cpu_percent']:.0f}% | RAM {s['ram_percent']:.0f}% ({s['ram_used_gb']}/{s['ram_total_gb']} GB) | Disk {s['disk_percent']:.0f}% used | {s['disk_free_gb']} GB free"
            self.logger.write("tool_success", tool="get_system_status", result=s)
            self._emit(on_update, title="System status", state="completed", step=1, total=1, detail=msg, tool="get_system_status")
            return msg
        match = re.match(r"(?:open|launch|start)\s+(.+)$", q)
        if match:
            app = match.group(1).strip()
            if app in {"this pc", "my computer"}:
                self._emit(on_update, title="Open This PC", state="running", step=1, total=1, tool="open_this_pc")
                ok, msg = open_this_pc()
                self.logger.write("tool_result", tool="open_this_pc", success=ok)
                self._emit(on_update, title="Open This PC", state="completed" if ok else "failed", step=1, total=1, detail=msg, tool="open_this_pc")
                return msg
            if app in {"file explorer", "explorer"}:
                app = "explorer"
            self._emit(on_update, title=f"Open {app}", state="running", step=1, total=1, tool="launch_app")
            ok, msg = launch_app(app)
            if not ok:
                ok, msg = launch_installed_app(app)
            self.logger.write("tool_result", tool="launch_app", app=app, success=ok)
            self._emit(on_update, title=f"Open {app}", state="completed" if ok else "failed", step=1, total=1, detail=msg, tool="launch_app")
            return msg
        if "list downloads" in q or "show downloads" in q:
            items = list_downloads()
            msg = "Your Downloads folder is empty or unavailable." if not items else "Latest Downloads:\n" + "\n".join(f"- {x}" for x in items[:20])
            self._emit(on_update, title="List Downloads", state="completed", step=1, total=1, detail=msg, tool="list_downloads")
            return msg
        match = re.search(r"find\s+(?:all\s+)?(?:the\s+)?(\w+)\s+files", q)
        if match:
            ext, results = match.group(1), find_files(match.group(1))
            msg = f"I couldn't find any .{ext} files in the user profile." if not results else "Matches:\n" + "\n".join(f"- {x}" for x in results[:20])
            self._emit(on_update, title=f"Find {ext} files", state="completed", step=1, total=1, detail=msg, tool="find_files")
            return msg
        match = re.match(r"create folder\s+(.+)$", q)
        if match:
            path = create_folder(match.group(1).strip())
            self.logger.write("tool_success", tool="create_folder", path=path)
            self._emit(on_update, title="Create folder", state="completed", step=1, total=1, detail=path, tool="create_folder")
            return f"Created folder: {path}"
        if q in {"help", "commands", "what can you do"}:
            return "I can speak replies, open This PC or installed apps, close apps with your confirmation, report system status, list Downloads, find files, create folders, and plan a protected college timetable task."
        if q in {"hello", "hi", "hey", "hello zikra", "hi zikra", "hey zikra"}:
            return "Hello Fahima. I am online and ready to help."
        return "That capability is not enabled yet. Try 'open chrome', 'show system status', or ask me to find a timetable."
