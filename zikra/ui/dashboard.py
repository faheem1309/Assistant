from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTextEdit, QLineEdit, QPushButton, QFrame, QGridLayout
)
from ..tools.system_tools import get_system_status

STYLE = """
QMainWindow, QWidget {
    background: #070b10;
    color: #d9f7ff;
    font-family: "Segoe UI";
}
QFrame#panel {
    background: #0b1118;
    border: 1px solid #1f5163;
    border-radius: 8px;
}
QLabel#title {
    font-size: 28px;
    font-weight: 700;
}
QLabel#sub {
    color: #65d9ff;
    font-size: 11px;
}
QLabel#metric {
    font-size: 20px;
    font-weight: 700;
}
QTextEdit, QLineEdit {
    background: #05080c;
    border: 1px solid #24586a;
    border-radius: 6px;
    padding: 8px;
    color: #d9f7ff;
}
QPushButton {
    background: #0e2430;
    border: 1px solid #28758e;
    border-radius: 6px;
    padding: 10px 16px;
    color: #c9f5ff;
}
QPushButton:hover {
    background: #143b4b;
}
"""

class ZikraWindow(QMainWindow):
    def __init__(self, orchestrator):
        super().__init__()
        self.orchestrator = orchestrator
        self.setWindowTitle("ZIKRA — Autonomous Windows Assistant")
        self.resize(1180, 720)
        self.setStyleSheet(STYLE)
        self._build()
        self._refresh_metrics()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_metrics)
        self.timer.start(2000)

    def _build(self):
        central = QWidget()
        self.setCentralWidget(central)
        main = QVBoxLayout(central)
        main.setContentsMargins(18, 18, 18, 18)

        header = QHBoxLayout()
        title = QLabel("ZIKRA")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch()
        status = QLabel("● ONLINE  |  WINDOWS AGENT v0.1")
        status.setObjectName("sub")
        header.addWidget(status)
        main.addLayout(header)

        grid = QGridLayout()
        grid.setSpacing(12)

        core = QFrame()
        core.setObjectName("panel")
        core_l = QVBoxLayout(core)
        core_l.addWidget(QLabel("ZIKRA CORE"))
        self.state = QLabel("READY")
        self.state.setObjectName("metric")
        self.state.setAlignment(Qt.AlignCenter)
        core_l.addStretch()
        core_l.addWidget(self.state)
        core_l.addWidget(QLabel("Natural-language command interface"))
        core_l.addStretch()
        grid.addWidget(core, 0, 0, 1, 2)

        self.cpu = self._metric_panel("CPU", "--")
        self.ram = self._metric_panel("RAM", "--")
        self.disk = self._metric_panel("DISK", "--")
        grid.addWidget(self.cpu, 0, 2)
        grid.addWidget(self.ram, 0, 3)
        grid.addWidget(self.disk, 0, 4)
        main.addLayout(grid)

        body = QHBoxLayout()
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        body.addWidget(self.log, 3)

        quick = QFrame()
        quick.setObjectName("panel")
        ql = QVBoxLayout(quick)
        ql.addWidget(QLabel("QUICK ACTIONS"))
        for label, command in [
            ("System Status", "show system status"),
            ("Open Chrome", "open chrome"),
            ("Open Notepad", "open notepad"),
            ("List Downloads", "list downloads"),
            ("Help", "help"),
        ]:
            b = QPushButton(label)
            b.clicked.connect(lambda _, c=command: self.run_command(c))
            ql.addWidget(b)
        ql.addStretch()
        body.addWidget(quick, 1)
        main.addLayout(body)

        command_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ask Zikra to do something...")
        self.input.returnPressed.connect(self.submit)
        command_row.addWidget(self.input)
        send = QPushButton("EXECUTE")
        send.clicked.connect(self.submit)
        command_row.addWidget(send)
        main.addLayout(command_row)

        self.log.append("ZIKRA initialized. Safe tool registry loaded.")
        self.log.append("Type 'help' for available v0.1 commands.")

    def _metric_panel(self, name, value):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.addWidget(QLabel(name))
        label = QLabel(value)
        label.setObjectName("metric")
        layout.addWidget(label)
        frame.value_label = label
        return frame

    def _refresh_metrics(self):
        try:
            s = get_system_status()
            self.cpu.value_label.setText(f"{s['cpu_percent']:.0f}%")
            self.ram.value_label.setText(f"{s['ram_percent']:.0f}%")
            self.disk.value_label.setText(f"{s['disk_percent']:.0f}%")
        except Exception as e:
            self.log.append(f"[MONITOR] {e}")

    def submit(self):
        text = self.input.text().strip()
        if text:
            self.run_command(text)
            self.input.clear()

    def run_command(self, text):
        self.state.setText("EXECUTING")
        self.log.append(f"> {text}")
        try:
            result = self.orchestrator.execute(text)
            self.log.append(result)
            self.state.setText("READY")
        except Exception as e:
            self.log.append(f"[ERROR] {e}")
            self.state.setText("ERROR")
