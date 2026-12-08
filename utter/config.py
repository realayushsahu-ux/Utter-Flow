"""Settings, paths and persistence for Utter."""
from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_NAME = "Utter"
APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
APP_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_FILE = APP_DIR / "settings.json"
DB_FILE = APP_DIR / "history.db"
ASSET_DIR = APP_DIR / "assets"
ASSET_DIR.mkdir(exist_ok=True)

# App categories, like Flow's "Personal messages / Work messages / Email / Other"
CATEGORIES = ["personal", "work", "email", "other"]
CATEGORY_LABELS = {
    "personal": "Personal messages",
    "work": "Work messages",
    "email": "Email",
    "other": "Everything else",
}


def app_key(name: str) -> str:
    """Normalise a user-typed app name to a process name: ' Signal.EXE ' -> 'signal'."""
    n = name.strip().strip('"').lower()
    if n.endswith(".exe"):
        n = n[:-4]
    return n.strip()


STYLES = ["formal", "casual", "very_casual"]
STYLE_LABELS = {
    "formal": "Formal - Caps + full punctuation",
    "casual": "Casual - Caps + light punctuation",
    "very_casual": "very casual - no caps, little punctuation",
}


@dataclass
class Settings:
    # Hotkeys
    hotkey: str = "ctrl+windows"            # hold to talk
    handsfree_key: str = "space"            # press while holding hotkey -> hands-free
    command_hotkey: str = "ctrl+windows+alt"  # hold to give an AI command on selected text
    repaste_hotkey: str = "alt+shift+z"     # paste the last dictation again

    # Speech engine
    engine: str = "groq"                    # groq (fast, falls back to local) | local
    local_model: str = "base"                # tiny | base | small | medium | large-v3-turbo
    language: str = "auto"                  # auto | en | hi | ...
    roman_hindi: bool = True                # write Hindi as Hinglish (Roman letters), not Devanagari
    hinglish_spellings: bool = False        # tidy Hinglish spellings: "nahin" -> "nahi", "bohot" -> "bahut"
    groq_api_key: str = ""
    groq_model: str = "whisper-large-v3-turbo"
    mic_device: str = ""                    # "" = system default

    # Text
    remove_fillers: bool = True
    voice_commands: bool = True             # "new line", "new paragraph", "bullet point", "scratch that"
    spoken_punctuation: bool = False        # "comma", "full stop", "question mark", "exclamation mark"
    ai_polish: bool = False                 # LLM cleanup of self-corrections / grammar
    ai_provider: str = "groq"               # ollama | groq
    ollama_model: str = "qwen2.5:3b"
    styles: dict = field(default_factory=lambda: {
        "personal": "casual", "work": "formal", "email": "formal", "other": "formal"})
    custom_apps: dict = field(default_factory=dict)     # {"work": ["figma"]} - user's own app -> category
    dictionary: list = field(default_factory=list)      # ["Kubernetes", "OpenAI"]
    replacements: dict = field(default_factory=dict)    # {"cloud code": "Claude Code"}
    snippets: dict = field(default_factory=dict)        # {"my email": "me@x.com"}

    # Behaviour
    sounds: bool = True
    show_idle_pill: bool = True
    pill_position: str = "bottom"           # bottom | top (centre of the screen)
    restore_clipboard: bool = True
    launch_at_startup: bool = False
    onboarded: bool = False
    tips_dismissed: bool = False            # Home "How to use" cards closed by the user


class SettingsStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.s = self._load()

    def _load(self) -> Settings:
        if SETTINGS_FILE.exists():
            try:
                data = json.loads(SETTINGS_FILE.read_text("utf-8"))
                base = Settings()
                for k, v in data.items():
                    if hasattr(base, k):
                        setattr(base, k, v)
                return base
            except Exception:
                pass
        return Settings()

    def save(self) -> None:
        with self._lock:
            tmp = SETTINGS_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self.s), indent=2, ensure_ascii=False), "utf-8")
            tmp.replace(SETTINGS_FILE)


settings = SettingsStore()
