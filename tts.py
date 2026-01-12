
import pyttsx3

_engine = pyttsx3.init()
_engine.setProperty("rate", 180)  # words-per-minute
_engine.setProperty("volume", 1.0)


def speak(text: str):
    if not text.strip():
        return
    _engine.say(text)
    _engine.runAndWait()
