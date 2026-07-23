from __future__ import annotations

import platform
import re
import subprocess
from typing import Optional


class Speaker:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._engine = None
        self._pyttsx3_checked = False

    def say(self, text: str) -> None:
        if not self.enabled:
            return

        clean_text = self._clean(text)
        if not clean_text:
            return

        if self._say_with_pyttsx3(clean_text):
            return

        self._say_with_system_tool(clean_text)

    def _say_with_pyttsx3(self, text: str) -> bool:
        if not self._pyttsx3_checked:
            self._pyttsx3_checked = True
            try:
                import pyttsx3

                self._engine = pyttsx3.init()
            except Exception:
                self._engine = None

        if self._engine is None:
            return False

        try:
            self._engine.say(text)
            self._engine.runAndWait()
            return True
        except Exception:
            return False

    def _say_with_system_tool(self, text: str) -> bool:
        system = platform.system().lower()

        if system == "windows":
            script = (
                "Add-Type -AssemblyName System.Speech; "
                "$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$speaker.Speak($args[0])"
            )
            return self._run(["powershell", "-NoProfile", "-Command", script, text])

        if system == "darwin":
            return self._run(["say", text])

        return self._run(["spd-say", text])

    def _run(self, command: list[str]) -> bool:
        try:
            subprocess.run(command, check=False, timeout=90)
            return True
        except Exception:
            return False

    def _clean(self, text: str) -> str:
        text = re.sub(r"\[\[COMMAND:[a-zA-Z0-9_-]+\]\]", "", text)
        text = re.sub(r"\[\[ACTION:\{.*?\}\]\]", "", text, flags=re.DOTALL)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
