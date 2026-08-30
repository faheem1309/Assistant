"""Opt-in microphone recognition for Zikra."""
from PySide6.QtCore import QThread, Signal


class VoiceCommandWorker(QThread):
    heard = Signal(str)
    failed = Signal(str)

    def __init__(self, continuous=False, parent=None):
        super().__init__(parent)
        self.continuous = continuous

    def run(self):
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                while not self.isInterruptionRequested():
                    try:
                        audio = recognizer.listen(source, timeout=4, phrase_time_limit=12)
                        command = recognizer.recognize_google(audio)
                        if command:
                            self.heard.emit(command)
                        if not self.continuous:
                            break
                    except sr.WaitTimeoutError:
                        if not self.continuous:
                            self.failed.emit("No speech was detected.")
                            break
                    except sr.UnknownValueError:
                        self.failed.emit("I could not understand that.")
                        if not self.continuous:
                            break
        except Exception as error:
            if not self.isInterruptionRequested():
                self.failed.emit(str(error))
