"""Microphone capture + UI sounds."""
from __future__ import annotations

import threading
import time
import wave
import winsound
from typing import Callable, Optional

import numpy as np
import sounddevice as sd

from .config import ASSET_DIR

SAMPLE_RATE = 16000


def _refresh_devices() -> None:
    """PortAudio reads the device list only once; restart it to see new/changed mics."""
    try:
        sd._terminate()
        sd._initialize()
        sd.default.reset()
    except Exception:
        pass


def list_input_devices() -> list[str]:
    names = []
    try:
        for d in sd.query_devices():
            if d["max_input_channels"] > 0 and d["name"] not in names:
                names.append(d["name"])
    except Exception:
        pass
    return names


class Recorder:
    """Records 16 kHz mono float32. Calls on_level(0..1) ~30x/sec."""

    def __init__(self) -> None:
        self._chunks: list[np.ndarray] = []
        self._stream: Optional[sd.InputStream] = None
        self._lock = threading.Lock()
        self.on_level: Callable[[float], None] = lambda v: None
        self.started_at = 0.0

    def _device_index(self, name: str):
        if not name:
            return None
        for i, d in enumerate(sd.query_devices()):
            if d["name"] == name and d["max_input_channels"] > 0:
                return i
        return None

    def start(self, device_name: str = "") -> None:
        self.stop(discard=True)
        self._chunks = []

        def cb(indata, frames, t, status):
            mono = indata[:, 0].copy()
            with self._lock:
                self._chunks.append(mono)
            rms = float(np.sqrt(np.mean(mono ** 2)) + 1e-9)
            # map roughly -60dB..-10dB to 0..1
            db = 20 * np.log10(rms)
            self.on_level(max(0.0, min(1.0, (db + 60) / 50)))

        last_err = None
        for attempt in range(3):
            if attempt:
                _refresh_devices()          # mic plugged in / enabled after Utter started
            for dev in self._candidates(device_name):
                try:
                    self._stream = sd.InputStream(
                        samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=512, device=dev, callback=cb)
                    self._stream.start()
                    self.started_at = time.time()
                    return
                except Exception as e:
                    last_err = e
                    self._stream = None
        raise RuntimeError(f"No working microphone: {last_err}")

    def _candidates(self, device_name: str) -> list:
        """Chosen mic, then the system default, then every other input (WASAPI/DirectSound/MME)."""
        out = []
        try:
            chosen = self._device_index(device_name)
            if chosen is not None:
                out.append(chosen)
            default_in = sd.default.device[0]
            if default_in is not None and default_in >= 0:
                out.append(default_in)
            for i, d in enumerate(sd.query_devices()):
                if d["max_input_channels"] > 0 and "stereo mix" not in d["name"].lower():
                    out.append(i)
        except Exception:
            pass
        seen, uniq = set(), []
        for i in out:
            if i not in seen:
                seen.add(i)
                uniq.append(i)
        return uniq or [None]

    def stop(self, discard: bool = False) -> np.ndarray:
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        with self._lock:
            audio = np.concatenate(self._chunks) if self._chunks else np.zeros(0, np.float32)
            self._chunks = []
        return np.zeros(0, np.float32) if discard else audio

    @property
    def active(self) -> bool:
        return self._stream is not None


# ---------------------------------------------------------------- UI sounds
def _tone(path, freqs, dur=0.09, vol=0.18):
    t = np.linspace(0, dur, int(44100 * dur), False)
    sig = np.zeros_like(t)
    seg = len(t) // len(freqs)
    for i, f in enumerate(freqs):
        s = slice(i * seg, (i + 1) * seg if i < len(freqs) - 1 else len(t))
        sig[s] = np.sin(2 * np.pi * f * t[s])
    env = np.minimum(1, np.minimum(t / 0.008, (dur - t) / 0.04))
    data = (sig * env * vol * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(data.tobytes())


SOUNDS = {
    "start": ASSET_DIR / "start.wav",
    "stop": ASSET_DIR / "stop.wav",
    "lock": ASSET_DIR / "lock.wav",
    "error": ASSET_DIR / "error.wav",
}


def ensure_sounds() -> None:
    specs = {"start": [880, 1320], "stop": [1320, 880], "lock": [988, 1319, 1568], "error": [330, 220]}
    for k, p in SOUNDS.items():
        if not p.exists():
            _tone(p, specs[k])


def play(name: str) -> None:
    try:
        winsound.PlaySound(str(SOUNDS[name]), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except Exception:
        pass
