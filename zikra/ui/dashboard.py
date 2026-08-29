from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QDialogButtonBox,
    QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QPushButton, QProgressBar, QTextEdit, QVBoxLayout, QWidget)
from ..tools.system_tools import get_system_status
from ..core.voice import VoiceService
from ..core.voice_commands import VoiceCommandWorker
from .task_worker import TaskWorker

STYLE = """
QMainWindow, QWidget { background:#070b10; color:#d9f7ff; font-family:'Segoe UI'; }
QFrame#panel { background:#0b1118; border:1px solid #1f5163; border-radius:10px; }
QLabel#title { font-size:28px; font-weight:700; letter-spacing:3px; }
QLabel#sub { color:#65d9ff; font-size:11px; }
QLabel#metric { font-size:20px; font-weight:700; }
QLabel#coreMark { font-size:44px; color:#65d9ff; }
QLabel#coreName { font-size:24px; font-weight:700; letter-spacing:5px; }
QLabel#coreState { color:#65d9ff; font-size:13px; font-weight:700; letter-spacing:2px; }
QTextEdit, QLineEdit { background:#05080c; border:1px solid #24586a; border-radius:6px; padding:8px; color:#d9f7ff; }
QPushButton { background:#0e2430; border:1px solid #28758e; border-radius:6px; padding:9px 13px; color:#c9f5ff; }
QPushButton:hover { background:#143b4b; }
QProgressBar { border:1px solid #24586a; border-radius:5px; text-align:center; height:15px; background:#05080c; }
QProgressBar::chunk { background:#31c7e8; border-radius:4px; }
"""

class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Zikra settings & permissions")
        form = QFormLayout(self)
        self.site = QLineEdit(settings.data.get("college_website", ""))
        self.creator = QLineEdit(settings.data.get("creator_name", ""))
        self.confirm = QCheckBox("Ask before downloads and file changes")
        self.confirm.setChecked(settings.data.get("confirm_file_changes", True))
        self.voice = QCheckBox("Speak Zikra's task responses")
        self.voice.setChecked(settings.data.get("voice_enabled", False))
        self.voice_commands = QCheckBox("Enable push-to-talk voice commands")
        self.voice_commands.setChecked(settings.data.get("voice_commands_enabled", False))
        policy = QLabel("Green / Yellow: automatic and logged\nOrange: confirmation required\nRed: blocked")
        policy.setWordWrap(True)
        form.addRow("College website", self.site)
        form.addRow("Creator name", self.creator)
        form.addRow("Permissions", self.confirm)
        form.addRow("Voice", self.voice)
        form.addRow("Microphone", self.voice_commands)
        form.addRow("Safety policy", policy)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def accept(self):
        self.settings.save(college_website=self.site.text().strip(), creator_name=self.creator.text().strip(), confirm_file_changes=self.confirm.isChecked(), voice_enabled=self.voice.isChecked(), voice_commands_enabled=self.voice_commands.isChecked())
        super().accept()

class ZikraWindow(QMainWindow):
    def __init__(self, orchestrator):
        super().__init__()
        self.orchestrator = orchestrator
        self.voice = VoiceService()
        self.pending_command = None
        self.voice_worker = None
        self.task_worker = None
        self.setWindowTitle("ZIKRA — Autonomous Windows Assistant")
        self.resize(1220, 760)
        self.setStyleSheet(STYLE)
        self._build()
        self._refresh_metrics()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_metrics)
        self.timer.start(2000)

    def _build(self):
        central = QWidget(); self.setCentralWidget(central)
        main = QVBoxLayout(central); main.setContentsMargins(18, 18, 18, 18); main.setSpacing(12)
        header = QHBoxLayout()
        title = QLabel("ZIKRA"); title.setObjectName("title"); header.addWidget(title)
        header.addStretch()
        settings = QPushButton("SETTINGS & PERMISSIONS"); settings.clicked.connect(self.open_settings); header.addWidget(settings)
        online = QLabel("● ONLINE  |  WINDOWS AGENT v0.2"); online.setObjectName("sub"); header.addWidget(online)
        main.addLayout(header)
        grid = QGridLayout(); grid.setSpacing(12)
        core = QFrame(); core.setObjectName("panel"); cl = QVBoxLayout(core); cl.setContentsMargins(28, 18, 28, 18)
        mark = QLabel("◉"); mark.setObjectName("coreMark"); mark.setAlignment(Qt.AlignCenter); cl.addWidget(mark)
        name = QLabel("ZIKRA"); name.setObjectName("coreName"); name.setAlignment(Qt.AlignCenter); cl.addWidget(name)
        self.state = QLabel("LISTENING"); self.state.setObjectName("coreState"); self.state.setAlignment(Qt.AlignCenter); cl.addWidget(self.state)
        self.prompt = QLabel('"How can I help?"'); self.prompt.setAlignment(Qt.AlignCenter); cl.addWidget(self.prompt)
        line = QFrame(); line.setFrameShape(QFrame.HLine); cl.addWidget(line)
        self.current = QLabel("CURRENT TASK\nWaiting for a command..."); self.current.setWordWrap(True); cl.addWidget(self.current)
        self.step_label = QLabel("STEP 0 / 0"); self.step_label.setObjectName("sub"); cl.addWidget(self.step_label)
        self.progress = QProgressBar(); self.progress.setRange(0, 100); self.progress.setValue(0); cl.addWidget(self.progress)
        grid.addWidget(core, 0, 0, 1, 2)
        self.cpu = self._metric_panel("CPU", "--"); self.ram = self._metric_panel("RAM", "--"); self.disk = self._metric_panel("DISK", "--")
        grid.addWidget(self.cpu, 0, 2); grid.addWidget(self.ram, 0, 3); grid.addWidget(self.disk, 0, 4); main.addLayout(grid)
        body = QHBoxLayout()
        history = QFrame(); history.setObjectName("panel"); hl = QVBoxLayout(history); hl.addWidget(QLabel("ACTIVITY HISTORY")); self.log = QTextEdit(); self.log.setReadOnly(True); hl.addWidget(self.log); body.addWidget(history, 3)
        side = QFrame(); side.setObjectName("panel"); sl = QVBoxLayout(side); sl.addWidget(QLabel("TOOL EXECUTION")); self.tool_status = QLabel("No tool active"); self.tool_status.setWordWrap(True); sl.addWidget(self.tool_status)
        sl.addSpacing(12); sl.addWidget(QLabel("QUICK ACTIONS"))
        for label, command in [("System Status", "show system status"), ("Open Chrome", "open chrome"), ("Open Notepad", "open notepad"), ("List Downloads", "list downloads"), ("Timetable task", "open Chrome, go to my college website, find the latest timetable PDF, download it, and put it in my College/Timetables folder")]:
            button = QPushButton(label); button.clicked.connect(lambda _, c=command: self.run_command(c)); sl.addWidget(button)
        sl.addStretch(); body.addWidget(side, 1); main.addLayout(body)
        row = QHBoxLayout(); self.input = QLineEdit(); self.input.setPlaceholderText("Ask Zikra to do something..."); self.input.returnPressed.connect(self.submit); row.addWidget(self.input)
        self.send = QPushButton("EXECUTE"); self.send.clicked.connect(self.submit); row.addWidget(self.send); main.addLayout(row)
        self.listen = QPushButton("LISTEN")
        self.listen.clicked.connect(self.listen_for_command)
        row.addWidget(self.listen)
        self.log.append("ZIKRA v0.2 initialized. Planning, permissions, and audit logging are active.")

    def _metric_panel(self, name, value):
        frame = QFrame(); frame.setObjectName("panel"); layout = QVBoxLayout(frame); layout.addWidget(QLabel(name)); label = QLabel(value); label.setObjectName("metric"); layout.addWidget(label); frame.value_label = label; return frame

    def _refresh_metrics(self):
        try:
            status = get_system_status(); self.cpu.value_label.setText(f"{status['cpu_percent']:.0f}%"); self.ram.value_label.setText(f"{status['ram_percent']:.0f}%"); self.disk.value_label.setText(f"{status['disk_percent']:.0f}%")
        except Exception as error: self.log.append(f"[MONITOR] {error}")

    def open_settings(self):
        SettingsDialog(self.orchestrator.settings, self).exec()

    def _speak(self, message):
        if self.orchestrator.settings.data.get("voice_enabled", False):
            self.voice.speak(message)

    def listen_for_command(self):
        if not self.orchestrator.settings.data.get("voice_commands_enabled", False):
            self.log.append("[VOICE] Enable push-to-talk voice commands in Settings first.")
            return
        if self.voice_worker and self.voice_worker.isRunning():
            return
        self.listen.setEnabled(False)
        self.listen.setText("LISTENING...")
        self.state.setText("LISTENING")
        self.voice_worker = VoiceCommandWorker(self)
        self.voice_worker.heard.connect(self._voice_heard)
        self.voice_worker.failed.connect(self._voice_failed)
        self.voice_worker.finished.connect(self._voice_finished)
        self.voice_worker.start()

    def _voice_heard(self, command):
        self.log.append(f"[VOICE] Heard: {command}")
        self.input.setText(command)
        self.run_command(command)

    def _voice_failed(self, error):
        self.log.append(f"[VOICE] {error}")
        self._speak("I could not understand that. Please try again.")

    def _voice_finished(self):
        self.listen.setEnabled(True)
        self.listen.setText("LISTEN")

    def submit(self):
        text = self.input.text().strip()
        if text: self.run_command(text); self.input.clear()

    def _task_update(self, update):
        label = update.state.upper().replace("_", " ")
        self.state.setText(label); self.current.setText(f"CURRENT TASK\n{update.title}\n{update.detail}")
        self.step_label.setText(f"STEP {update.step} / {update.total}")
        self.progress.setValue(int((update.step / update.total) * 100) if update.total else 0)
        self.tool_status.setText(f"{update.tool or 'planner'} • {label}")
        self.log.append(f"[{label}] {update.title}" + (f" — {update.detail}" if update.detail else ""))

    def run_command(self, text, confirmed=False):
        if self.task_worker and self.task_worker.isRunning():
            self.log.append("[TASK] Zikra is already working on a task.")
            return
        self.pending_command = text
        self.log.append(f"> {text}")
        self.send.setEnabled(False)
        self.task_worker = TaskWorker(self.orchestrator, text, confirmed, self)
        self.task_worker.updated.connect(self._task_update)
        self.task_worker.completed.connect(self._task_completed)
        self.task_worker.failed.connect(self._task_failed)
        self.task_worker.finished.connect(lambda: self.send.setEnabled(True))
        self.task_worker.start()

    def _task_completed(self, command, result, confirmed):
        self.log.append(result)
        self._speak(result)
        if result.startswith("CONFIRM:"):
            if self._confirm(result):
                QTimer.singleShot(0, lambda: self.run_command(command, confirmed=True))
            else:
                self._task_update(type("Update", (), {"title":"Task cancelled", "state":"waiting", "step":0, "total":0, "detail":"No changes were made.", "tool":"permissions"})())
        elif "add your college website" not in result.lower():
            self.state.setText("LISTENING")

    def _task_failed(self, error):
        self.log.append(f"[ERROR] {error}")
        self.state.setText("ERROR")
        self._speak("The task failed. Check the activity history for details.")

    def _confirm(self, message):
        self._speak("I need your approval before downloading or changing files.")
        dialog = QDialog(self); dialog.setWindowTitle("Confirm file action"); layout = QVBoxLayout(dialog); layout.addWidget(QLabel(message)); layout.addWidget(QLabel("Continue only if you want Zikra to make these changes."))
        buttons = QDialogButtonBox(QDialogButtonBox.Yes | QDialogButtonBox.No); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        return dialog.exec() == QDialog.Accepted

    def closeEvent(self, event):
        if self.task_worker and self.task_worker.isRunning():
            self.task_worker.wait(3000)
        self.voice.stop()
        event.accept()
