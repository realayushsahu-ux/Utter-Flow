"""How long each stage of a dictation takes (record, speech to text, AI cleanup, paste), averaged per session."""
from __future__ import annotations

import threading
from collections import deque

STAGES = (("record", "Recording"), ("stt", "Speech to text"), ("ai", "AI cleanup"), ("paste", "Paste"))


class StageTimes:
    """Keeps the last `keep` timings of every stage and averages them."""

    def __init__(self, keep: int = 50) -> None:
        self._lock = threading.Lock()
        self._runs = {key: deque(maxlen=keep) for key, _name in STAGES}

    def add(self, stage: str, seconds: float | None) -> None:
        if seconds is None or stage not in self._runs or seconds < 0:
            return
        with self._lock:
            self._runs[stage].append(float(seconds))

    def average(self, stage: str) -> float | None:
        with self._lock:
            runs = list(self._runs.get(stage, ()))
        return sum(runs) / len(runs) if runs else None

    def count(self, stage: str = "stt") -> int:
        with self._lock:
            return len(self._runs.get(stage, ()))

    def summary(self) -> str:
        """One line for Settings, e.g. 'Recording 4.2 s · Speech to text 0.61 s · Paste 0.05 s (3 dictations)'."""
        parts = []
        for key, name in STAGES:
            avg = self.average(key)
            if avg is not None:
                parts.append(f"{name} {avg:.1f} s" if avg >= 10 else f"{name} {avg:.2f} s")
        if not parts:
            return "No dictations yet this session."
        n = max(self.count(key) for key, _name in STAGES)
        return " · ".join(parts) + f"  ({n} dictation{'s' if n != 1 else ''})"
