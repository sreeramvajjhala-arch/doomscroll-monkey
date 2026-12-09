"""Optional subtle retro sound effects synthesized with stdlib wave + QSoundEffect."""

from __future__ import annotations

import math
import struct
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QSoundEffect


class SoundPlayer:
    """Plays gentle synthesized retro chimes when enabled; safely no-ops otherwise."""

    def __init__(self) -> None:
        self._effects: dict[str, QSoundEffect] = {}
        self._temp_dir = Path(tempfile.gettempdir()) / "doomscroll_dragon_sfx"

    def play(self, name: str, enabled: bool) -> None:
        if not enabled:
            return
        try:
            effect = self._effects.get(name)
            if effect is None:
                wav_path = self._ensure_wav(name)
                if wav_path is None:
                    return
                effect = QSoundEffect()
                effect.setSource(QUrl.fromLocalFile(str(wav_path)))
                effect.setVolume(0.25)
                self._effects[name] = effect
            effect.play()
        except Exception:
            pass

    def _ensure_wav(self, name: str) -> Path | None:
        notes = {
            "pet": [(523.25, 0.08), (659.25, 0.10)],
            "celebrate": [(523.25, 0.09), (659.25, 0.09), (783.99, 0.16)],
        }.get(name)
        if notes is None:
            return None

        self._temp_dir.mkdir(parents=True, exist_ok=True)
        path = self._temp_dir / f"{name}.wav"
        if not path.exists():
            sample_rate = 22050
            frames = bytearray()
            for freq, dur in notes:
                count = int(sample_rate * dur)
                for i in range(count):
                    env = min(1.0, i / 200.0, (count - i) / 400.0)
                    sample = math.sin(2.0 * math.pi * freq * (i / sample_rate)) * 0.35 * env
                    frames.extend(struct.pack("<h", int(sample * 32767)))
            with wave.open(str(path), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(bytes(frames))
        return path
