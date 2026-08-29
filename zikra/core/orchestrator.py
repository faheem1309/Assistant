import re
from dataclasses import dataclass

from .logger import AuditLogger
from .permissions import PermissionManager, Risk
from .settings import Settings
from ..tools.system_tools import get_system_status
from ..tools.windows_tools import launch_app
from ..tools.filesystem_tools import list_downloads, find_files, create_folder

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
        self._emit(callback, title="Open Chrome", state="running", step=4, total=len(steps), tool="launch_app")
        ok, message = launch_app("chrome")
        if not ok:
            self._emit(callback, title="Open Chrome", state="failed", step=4, total=len(steps), detail=message, tool="launch_app")
            return message
        self._emit(callback, title="Open Chrome", state="completed", step=4, total=len(steps), detail=message, tool="launch_app")
        self._emit(callback, title="Browser automation pending", state="waiting", step=5, total=len(steps), detail="Chrome is open. Website discovery and download need the browser automation adapter.", tool="browser")
        self.logger.write("task_waiting", command=raw, reason="browser_adapter_not_configured")
        return "Chrome is open. The task is paused before navigation because browser automation is not configured yet."

    def execute(self, text, confirmed=False, on_update=None):
        raw, q = text.strip(), text.strip().lower()
        self.logger.write("command_received", command=raw)
        self._emit(on_update, title="Understanding request", state="running", step=1, total=1, detail=raw)
        if "timetable" in q or ("download" in q and "college" in q):
            return self._timetable_plan(raw, confirmed, on_update)
        if any(x in q for x in ["system status", "system health", "cpu usage", "ram usage", "computer status"]):
            s = get_system_status()
            msg = f"CPU {s['cpu_percent']:.0f}% | RAM {s['ram_percent']:.0f}% ({s['ram_used_gb']}/{s['ram_total_gb']} GB) | Disk {s['disk_percent']:.0f}% used | {s['disk_free_gb']} GB free"
            self.logger.write("tool_success", tool="get_system_status", result=s)
            self._emit(on_update, title="System status", state="completed", step=1, total=1, detail=msg, tool="get_system_status")
            return msg
        match = re.match(r"(?:open|launch|start)\s+(.+)$", q)
        if match:
            app = match.group(1).strip()
            self._emit(on_update, title=f"Open {app}", state="running", step=1, total=1, tool="launch_app")
            ok, msg = launch_app(app)
            self.logger.write("tool_result", tool="launch_app", app=app, success=ok)
            self._emit(on_update, title=f"Open {app}", state="completed" if ok else "failed", step=1, total=1, detail=msg, tool="launch_app")
            return msg
        if "list downloads" in q or "show downloads" in q:
            items = list_downloads()
            msg = "Your Downloads folder is empty or unavailable." if not items else "Latest Downloads:\n" + "\n".join(f"• {x}" for x in items[:20])
            self._emit(on_update, title="List Downloads", state="completed", step=1, total=1, detail=msg, tool="list_downloads")
            return msg
        match = re.search(r"find\s+(?:all\s+)?(?:the\s+)?(\w+)\s+files", q)
        if match:
            ext, results = match.group(1), find_files(match.group(1))
            msg = f"I couldn't find any .{ext} files in the user profile." if not results else "Matches:\n" + "\n".join(f"• {x}" for x in results[:20])
            self._emit(on_update, title=f"Find {ext} files", state="completed", step=1, total=1, detail=msg, tool="find_files")
            return msg
        match = re.match(r"create folder\s+(.+)$", q)
        if match:
            path = create_folder(match.group(1).strip())
            self.logger.write("tool_success", tool="create_folder", path=path)
            self._emit(on_update, title="Create folder", state="completed", step=1, total=1, detail=path, tool="create_folder")
            return f"Created folder: {path}"
        if q in {"help", "commands", "what can you do"}:
            return "I can open approved apps, report system status, list Downloads, find files, create folders, and plan a protected college timetable task."
        return "That capability is not enabled yet. Try 'open chrome', 'show system status', or ask me to find a timetable."
