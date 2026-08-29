import re
from .logger import AuditLogger
from ..tools.system_tools import get_system_status
from ..tools.windows_tools import launch_app
from ..tools.filesystem_tools import list_downloads, find_files, create_folder

class ZikraOrchestrator:
    def __init__(self):
        self.logger = AuditLogger()

    def execute(self, text):
        raw = text.strip()
        q = raw.lower()
        self.logger.write("command_received", command=raw)

        if any(x in q for x in [
            "system status", "system health", "cpu usage",
            "ram usage", "computer status"
        ]):
            s = get_system_status()
            msg = (
                f"CPU {s['cpu_percent']:.0f}% | RAM {s['ram_percent']:.0f}% "
                f"({s['ram_used_gb']}/{s['ram_total_gb']} GB) | "
                f"Disk {s['disk_percent']:.0f}% used | "
                f"{s['disk_free_gb']} GB free"
            )
            self.logger.write("tool_success", tool="get_system_status", result=s)
            return msg

        m = re.match(r"(?:open|launch|start)\s+(.+)$", q)
        if m:
            app = m.group(1).strip()
            ok, msg = launch_app(app)
            self.logger.write("tool_result", tool="launch_app", app=app, success=ok)
            return msg

        if "list downloads" in q or "show downloads" in q:
            items = list_downloads()
            if not items:
                return "Your Downloads folder is empty or unavailable."
            return "Latest Downloads:\n" + "\n".join(f"• {x}" for x in items[:20])

        m = re.search(r"find\s+(?:all\s+)?(?:the\s+)?(\w+)\s+files", q)
        if m:
            ext = m.group(1)
            results = find_files(ext)
            if not results:
                return f"I couldn't find any .{ext} files in the user profile."
            return "Matches:\n" + "\n".join(f"• {x}" for x in results[:20])

        m = re.match(r"create folder\s+(.+)$", q)
        if m:
            name = m.group(1).strip()
            path = create_folder(name)
            self.logger.write("tool_success", tool="create_folder", path=path)
            return f"Created folder: {path}"

        if q in {"help", "commands", "what can you do"}:
            return (
                "I can currently: open approved apps, report CPU/RAM/disk status, "
                "list Downloads, find files by extension, and create folders in Documents."
            )

        return (
            "That capability is not enabled in v0.1. Try: "
            "'open chrome', 'show system status', 'list downloads', "
            "'find pdf files', or 'create folder Reports'."
        )
