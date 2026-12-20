"""Speech-to-text engines: local faster-whisper (free, offline) or Groq cloud (fastest)."""
from __future__ import annotations

import io
import os
import re
import threading
import time
import wave

import numpy as np
import requests

from . import net
from .audio import SAMPLE_RATE


RETRY_DELAY = 0.3
IDLE_UNLOAD_SECONDS = 15 * 60   # Groq-only use this long -> free the offline model's RAM
BUSY_NOTICE = "Groq busy - using offline model"


class GroqHTTPError(RuntimeError):
    def __init__(self, status: int, body: str = "") -> None:
        super().__init__(f"Groq error {status}: {body}")
        self.status = status


class Transcriber:
    def __init__(self) -> None:
        self._model = None
        self._model_name = None
        self._lock = threading.Lock()
        self.loading = False
        self._last_used = 0.0         # monotonic time the local model was last loaded/used
        self.last_notice = ""        # short pill note about the last transcription, if any

    # ------------------------------------------------------------ local
    def load_local(self, name: str) -> None:
        with self._lock:
            self._last_used = time.monotonic()
            if self._model is not None and self._model_name == name:
                return
            self.loading = True
            try:
                from faster_whisper import WhisperModel
                threads = max(1, (os.cpu_count() or 4))
                try:
                    self._model = WhisperModel(name, device="cuda", compute_type="float16")
                except Exception:
                    self._model = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads)
                self._model_name = name
                # warm-up so the first real dictation is fast
                list(self._model.transcribe(np.zeros(SAMPLE_RATE, np.float32), beam_size=1)[0])
            finally:
                self.loading = False
                self._last_used = time.monotonic()

    def unload_if_idle(self, idle: float = IDLE_UNLOAD_SECONDS, now: float | None = None) -> bool:
        """Drop the local model if it has not been used for `idle` seconds (frees its memory).
        It is loaded again automatically the next time an offline fallback needs it."""
        if not self._lock.acquire(blocking=False):
            return False              # loading or in use right now
        try:
            if self._model is None:
                return False
            now = time.monotonic() if now is None else now
            if now - self._last_used < idle:
                return False
            self._model = None
            self._model_name = None
        finally:
            self._lock.release()
        import gc
        gc.collect()
        return True

    def _local(self, audio: np.ndarray, s) -> str:
        self.load_local(s.local_model)
        lang = whisper_lang(s)
        prompt = _prompt(s)
        segments, _info = self._model.transcribe(
            audio,
            language=lang,
            beam_size=1,
            vad_filter=False,
            condition_on_previous_text=False,
            initial_prompt=prompt or None,
            without_timestamps=True,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        self._last_used = time.monotonic()
        return text

    # ------------------------------------------------------------ groq
    def _groq(self, audio: np.ndarray, s) -> str:
        if not s.groq_api_key:
            raise RuntimeError("Add your Groq API key in Settings")
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
        data = {"model": s.groq_model, "response_format": "json", "temperature": "0"}
        data["language"] = whisper_lang(s)
        p = _prompt(s)
        if p:
            data["prompt"] = p[:800]
        r = net.groq_session().post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {s.groq_api_key}"},
            files={"file": ("audio.wav", buf.getvalue(), "audio/wav")},
            data=data, timeout=30)
        if r.status_code != 200:
            raise GroqHTTPError(r.status_code, r.text[:150])
        return r.json().get("text", "").strip()

    # ------------------------------------------------------------ public
    def transcribe(self, audio: np.ndarray, s) -> str:
        self.last_notice = ""
        if audio.size < SAMPLE_RATE * 0.25:
            return ""
        # trim near-silent audio quickly
        if float(np.max(np.abs(audio))) < 0.01:
            return ""
        audio = boost_quiet(trim_silence(audio))
        if s.engine == "groq" and s.groq_api_key:
            for attempt in range(2):          # one quick retry for network blips / Groq hiccups
                try:
                    return self._groq(audio, s)
                except (requests.Timeout, requests.ConnectionError):
                    pass
                except GroqHTTPError as e:
                    if e.status == 429:        # rate limited -> go offline right away
                        self.last_notice = BUSY_NOTICE
                        return self._local(audio, s)
                    if e.status < 500:
                        raise                  # wrong key, bad request... retrying won't help
                if attempt == 0:
                    time.sleep(RETRY_DELAY)
            return self._local(audio, s)      # still failing -> offline fallback
        return self._local(audio, s)


def trim_silence(audio: np.ndarray, frame: int = 320) -> np.ndarray:
    """Cut leading/trailing silence (fast energy gate; keeps 200 ms padding)."""
    n = len(audio) // frame
    if n < 3:
        return audio
    rms = np.sqrt(np.mean(audio[: n * frame].reshape(n, frame) ** 2, axis=1))
    thr = max(0.006, float(np.percentile(rms, 20)) * 2.5)
    voiced = np.where(rms > thr)[0]
    if voiced.size == 0:
        return audio
    a = max(0, (voiced[0] - 10) * frame)
    b = min(len(audio), (voiced[-1] + 11) * frame)
    return audio[a:b]


def boost_quiet(audio: np.ndarray, target: float = 0.5, quiet_below: float = 0.25,
                max_gain: float = 10.0) -> np.ndarray:
    """Raise very quiet recordings (soft voice, far mic) so Whisper hears them clearly.

    Only touches audio whose peak is below `quiet_below`; gain is capped so
    background hiss is not blown up. Normal-volume audio is returned unchanged.
    """
    if audio.size == 0:
        return audio
    peak = float(np.max(np.abs(audio)))
    if peak <= 0 or peak >= quiet_below:
        return audio
    gain = min(max_gain, target / peak)
    return np.clip(audio * gain, -1.0, 1.0).astype(np.float32)


def whisper_lang(s):
    """Always Hindi or English, never auto-detect: it can guess another language, or hear an
    Indian accent as English and translate Hindi. Hindi mode also writes English correctly."""
    return "en" if s.language == "en" else "hi"


HINGLISH_HINT = "Haan, main kal office aaunga. Okay, let's meet at 6 pm, theek hai?"
ENGLISH_HINT = "Hello, how are you? I'm doing well, thanks."


def _prompt(s) -> str:
    """Style hint for Whisper: it copies the script, language mix and punctuation of the prompt.
    Written as natural speech (never labels like 'Vocabulary:', which Whisper can echo back)."""
    base = ENGLISH_HINT if s.language == "en" else HINGLISH_HINT
    words = ["Utter"] + list(s.dictionary) + list(s.replacements.values())
    return base + " " + ", ".join(words[:60]) + "."


HALLUCINATIONS = {
    "thank you.", "thanks for watching!", "thank you for watching.", "you", ".",
    "thanks for watching.", "bye.", "subscribe.", "utter.",
    HINGLISH_HINT.lower(), ENGLISH_HINT.lower(),
    # the same made-up lines in Hindi mode
    "धन्यवाद", "देखने के लिए धन्यवाद", "वीडियो देखने के लिए धन्यवाद", "सब्सक्राइब करें",
}


def is_hallucination(text: str, s=None) -> bool:
    """True for text Whisper makes up on silence. With settings, this includes an echo of the
    whole style hint plus its word list ("... theek hai? Utter, Kubernetes."), not only the hint."""
    t = text.strip().lower()
    if t in HALLUCINATIONS or t.rstrip(" .!।") in HALLUCINATIONS:
        return True
    if s is None:
        return False
    for hint in (HINGLISH_HINT.lower(), ENGLISH_HINT.lower()):
        if t.startswith(hint):
            rest = [w.strip(" .,") for w in t[len(hint):].split(",")]
            words = {w.lower() for w in ["Utter"] + list(s.dictionary) + list(s.replacements.values())}
            return all(w in words for w in rest if w)
    return False


LONG_CLIP_SECONDS = 20.0
_TRAILING_JUNK = re.compile(
    r"(?<=[.!?।])\s*(?:thank you|thanks|(?:thank you|thanks)(?: so much)? for watching"
    r"|(?:please )?subscribe)[.!।]*\s*$",
    re.IGNORECASE,
)


def strip_trailing_hallucination(text: str, seconds: float) -> str:
    """Whisper often invents a closing "Thank you." / "Thanks for watching." on long clips that end
    in silence. Drop it when it is its own last sentence after real speech in a clip of 20 s or more."""
    if seconds < LONG_CLIP_SECONDS or not text:
        return text
    m = _TRAILING_JUNK.search(text)
    return text[:m.start()].rstrip() if m else text
