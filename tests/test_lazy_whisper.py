"""faster-whisper is heavy: it must only be imported when the local model is really needed."""
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from utter import app as app_mod
from utter.config import settings

HEAVY = ("faster_whisper", "ctranslate2")


def test_importing_the_app_does_not_load_faster_whisper():
    code = ("import sys, utter.app; "
            f"print(','.join(m for m in sys.modules if m.split('.')[0] in {HEAVY!r}))")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=Path(__file__).resolve().parent.parent, env=env, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""


def test_groq_mode_never_loads_the_local_model(monkeypatch):
    monkeypatch.setattr(settings.s, "engine", "groq")
    monkeypatch.setattr(settings.s, "groq_api_key", "demo-key")
    emitted, loaded = [], []
    fake = SimpleNamespace(
        b=SimpleNamespace(model_ready=SimpleNamespace(emit=emitted.append)),
        transcriber=SimpleNamespace(load_local=loaded.append),
    )
    started = []
    monkeypatch.setattr(app_mod.threading, "Thread", lambda *a, **k: started.append(k))
    app_mod.UtterApp._load_model(fake)
    assert loaded == [] and started == []
    assert "Groq" in emitted[0]


def test_local_mode_loads_the_model_in_the_background(monkeypatch):
    monkeypatch.setattr(settings.s, "engine", "local")
    monkeypatch.setattr(settings.s, "local_model", "base")
    emitted, loaded = [], []
    fake = SimpleNamespace(
        b=SimpleNamespace(model_ready=SimpleNamespace(emit=emitted.append)),
        transcriber=SimpleNamespace(load_local=loaded.append),
    )

    class InlineThread:
        def __init__(self, target, daemon):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(app_mod.threading, "Thread", InlineThread)
    app_mod.UtterApp._load_model(fake)
    assert loaded == ["base"]
    assert emitted[-1].startswith("Ready")
