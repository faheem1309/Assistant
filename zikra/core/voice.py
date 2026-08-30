"""Non-blocking local text-to-speech for Zikra."""
from queue import Queue
from threading import Event, Thread


class VoiceService:
    def __init__(self):
        self._queue = Queue()
        self._stopped = Event()
        self._thread = Thread(target=self._run, name="zikra-voice", daemon=True)
        self._thread.start()

    def speak(self, text):
        """Queue a short message; never block the UI or task runner."""
        if text:
            self._queue.put(str(text).replace("\n", " ")[:400])

    def stop(self):
        self._stopped.set()
        self._queue.put(None)

    def _run(self):
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", 185)
            # Prefer a clearly feminine installed Windows voice when present, while
            # falling back cleanly to the system's default local voice.
            voices = engine.getProperty("voices")
            preferred = next((voice for voice in voices
                              if any(word in (voice.name or "").lower()
                                     for word in ("zira", "hazel", "female", "woman"))), None)
            if preferred:
                engine.setProperty("voice", preferred.id)
        except Exception:
            return
        while not self._stopped.is_set():
            message = self._queue.get()
            if message is None:
                break
            try:
                engine.say(message)
                engine.runAndWait()
            except Exception:
                # Voice is optional: failures must not interrupt assistant tasks.
                continue
