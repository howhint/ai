from __future__ import annotations

import os


class MicrophoneInput:
    """Return microphone transcripts, with typed input as a safe fallback."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._recognizer = None
        self._microphone = None
        if not enabled:
            return
        try:
            import speech_recognition as sr

            self._recognizer = sr.Recognizer()
            self._microphone = sr.Microphone()
        except (ImportError, OSError) as exc:
            print("Microphone unavailable; using typed input:", exc)

    def listen(self) -> str:
        if self._recognizer is None or self._microphone is None:
            return input("You: ").strip()

        import speech_recognition as sr

        print("Listening...")
        try:
            with self._microphone as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = self._recognizer.listen(
                    source,
                    timeout=float(os.environ.get("MIC_LISTEN_TIMEOUT", "10")),
                    phrase_time_limit=float(os.environ.get("MIC_PHRASE_LIMIT", "20")),
                )
            transcript = self._recognizer.recognize_google(audio).strip()
            print("You:", transcript)
            return transcript
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            print("I could not understand that.")
            return ""
        except (sr.RequestError, OSError) as exc:
            print("Speech recognition error; type this message instead:", exc)
            return input("You: ").strip()
