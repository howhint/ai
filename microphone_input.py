from __future__ import annotations

import ctypes
import time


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

        self._wait_for_space(True)
        print("Listening... keep holding Space.")
        frames = []
        try:
            with self._microphone as source:
                while self._space_is_down():
                    frames.append(source.stream.read(source.CHUNK))

                audio = sr.AudioData(
                    b"".join(frames),
                    source.SAMPLE_RATE,
                    source.SAMPLE_WIDTH,
                )
            print("Space released. Transcribing...")
            if not frames:
                return ""
            transcript = self._recognizer.recognize_google(audio).strip()
            print("You:", transcript)
            self._wait_for_space(False)
            return transcript
        except sr.UnknownValueError:
            print("I could not understand that.")
            self._wait_for_space(False)
            return ""
        except (sr.RequestError, OSError) as exc:
            print("Speech recognition error; type this message instead:", exc)
            return input("You: ").strip()

    @staticmethod
    def _space_is_down() -> bool:
        # GetAsyncKeyState's high bit is set for as long as the key is held.
        return bool(ctypes.windll.user32.GetAsyncKeyState(0x20) & 0x8000)

    def _wait_for_space(self, pressed: bool) -> None:
        prompt = "Hold Space to talk..." if pressed else None
        if prompt:
            print(prompt)
        while self._space_is_down() != pressed:
            time.sleep(0.01)
