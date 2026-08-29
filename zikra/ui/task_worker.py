from PySide6.QtCore import QThread, Signal


class TaskWorker(QThread):
    """Runs tools away from the Qt event loop and forwards structured updates."""
    updated = Signal(object)
    completed = Signal(str, str, bool)
    failed = Signal(str)

    def __init__(self, orchestrator, command, confirmed=False, parent=None):
        super().__init__(parent)
        self.orchestrator = orchestrator
        self.command = command
        self.confirmed = confirmed

    def run(self):
        try:
            result = self.orchestrator.execute(self.command, confirmed=self.confirmed, on_update=self.updated.emit)
            self.completed.emit(self.command, result, self.confirmed)
        except Exception as error:
            self.failed.emit(str(error))
