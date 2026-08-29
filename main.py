from zikra.core.orchestrator import ZikraOrchestrator
from zikra.ui.dashboard import ZikraWindow
from PySide6.QtWidgets import QApplication
import sys

def main():
    app = QApplication(sys.argv)
    orchestrator = ZikraOrchestrator()
    window = ZikraWindow(orchestrator)
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
