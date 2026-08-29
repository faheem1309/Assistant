"""Push-to-talk speech recognition. It never listens until the user presses Listen."""
from PySide6.QtCore import QThread, Signal


class VoiceCommandWorker(QThread):
    heard = Signal(str)
    failed = Signal(str)

    def run(self):
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=6, phrase_time_limit=12)
            self.heard.emit(recognizer.recognize_google(audio))
        except Exception as error:
            self.failed.emit(str(error))
