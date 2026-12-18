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


# Command Mode presets: say the short name, the AI gets the full instruction.
COMMAND_PRESETS = {
    "shorter": "Make this shorter and more concise. Keep the meaning and the language.",
    "fix grammar": "Fix grammar, spelling and punctuation only. Keep the wording and the language.",
    "translate to English": "Translate this into natural, fluent English.",
    "more formal": "Rewrite this in a polite, professional tone.",
    "more friendly": "Rewrite this in a warm, friendly, casual tone.",
    "bullet points": "Turn this into a short bulleted list of the key points.",
}


# Choices for the maximum recording length (minutes); recording stops by itself after this.
RECORD_LIMIT_CHOICES = (2, 4, 6, 10, 15, 30)
DEFAULT_RECORD_MINUTES = 6


def record_limit_seconds(minutes) -> int:
    """Maximum recording length in seconds. Bad or out-of-range values fall back to
    the nearest sensible limit (1-30 minutes; non-numbers -> the 6 minute default)."""
    try:
        m = float(minutes)
    except (TypeError, ValueError):
        m = DEFAULT_RECORD_MINUTES
    if m != m:                                   # NaN
        m = DEFAULT_RECORD_MINUTES
    return int(min(max(m, 1), 30) * 60)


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
    language: str = "hinglish"              # hinglish (Hindi + English) | en (English only)
    roman_hindi: bool = True                # write Hindi as Hinglish (Roman letters), not Devanagari
    hinglish_spellings: bool = False        # tidy Hinglish spellings: "nahin" -> "nahi", "bohot" -> "bahut"
    groq_api_key: str = ""
    groq_model: str = "whisper-large-v3-turbo"
    mic_device: str = ""                    # "" = system default
    instant_start: bool = False             # keep the mic open so the 0.3 s before the hotkey is kept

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
    command_presets: dict = field(default_factory=lambda: dict(COMMAND_PRESETS))  # Command Mode shortcuts

    # Behaviour
    sounds: bool = True
    show_idle_pill: bool = True
    pill_position: str = "bottom"           # bottom | top (centre of the screen)
    restore_clipboard: bool = True
    max_record_minutes: int = DEFAULT_RECORD_MINUTES  # recording stops by itself after this
    launch_at_startup: bool = False
    onboarded: bool = False
    tips_dismissed: bool = False            # Home "How to use" cards closed by the user


# Settings that hold one of a few fixed words, compared exactly by the app
CHOICES = {"engine": ("groq", "local"), "ai_provider": ("groq", "ollama"), "pill_position": ("bottom", "top")}


def _same_kind(default, value) -> bool:
    """True if a loaded value has the default's type, so a damaged settings.json
    (e.g. "styles": null) falls back to the default instead of crashing later."""
    if isinstance(default, bool) or isinstance(value, bool):
        return isinstance(default, bool) and isinstance(value, bool)
    if isinstance(default, (int, float)):
        return isinstance(value, (int, float))
    return isinstance(value, type(default))


def _as_text(value) -> str | None:
    """A hand-typed number ("my pin": 1234) becomes "1234"; null, true/false, lists and objects -> None."""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return None


def _clean_vocab(s: Settings) -> None:
    """Dictionary words, replacements, snippets, Command presets and custom app names must be text,
    or dictation (and the Settings page) crashes on them. Styles, the language and fixed choices are tidied too."""
    s.dictionary = [w for w in map(_as_text, s.dictionary) if w is not None]
    for key in ("replacements", "snippets", "command_presets"):
        setattr(s, key, {k: v for k, v in ((k, _as_text(v)) for k, v in getattr(s, key).items())
                         if v is not None})
    # "custom_apps": {"work": "Figma.exe"} typed by hand: one name becomes a one-item list of
    # process names, so "fig" isn't matched inside "figma" and "Add app" can't crash on a string
    apps = {}
    for cat, names in s.custom_apps.items():
        if cat in CATEGORIES:
            names = [names] if isinstance(names, str) else names if isinstance(names, list) else []
            keys = [app_key(n) for n in names if isinstance(n, str)]
            apps[cat] = list(dict.fromkeys(k for k in keys if k))
    s.custom_apps = apps
    # "styles": {"work": "Casual"} or "very casual" typed by hand means the style, not silently formal;
    # an unknown style or a non-text one is dropped, so that app type uses the "formal" fallback
    styles = {}
    for cat, style in s.styles.items():
        style = style.strip().lower().replace(" ", "_").replace("-", "_") if isinstance(style, str) else None
        if style in STYLES:
            styles[cat] = style
    s.styles = styles
    # Only Hindi and English are supported. Older settings ("auto", "hi", "fr"...) become Hindi + English.
    s.language = "en" if s.language.strip().lower() in ("en", "english") else "hinglish"
    # "engine": "Groq" or "pill_position": "Top" typed by hand would never match "groq" / "top" and
    # silently pick the other choice; an unknown value falls back to the default
    base = Settings()
    for key, choices in CHOICES.items():
        value = getattr(s, key).strip().lower()
        setattr(s, key, value if value in choices else getattr(base, key))
    # A key pasted into settings.json with a space or newline breaks the Authorization header,
    # and a blank one would still count as "has a key"; blank model names fall back to the default
    s.groq_api_key = s.groq_api_key.strip()
    for key in ("groq_model", "ollama_model"):
        setattr(s, key, getattr(s, key).strip() or getattr(base, key))


class SettingsStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.s = self._load()

    def _load(self) -> Settings:
        if SETTINGS_FILE.exists():
            try:
                # utf-8-sig: Notepad or PowerShell can save the file with a BOM, which json.loads
                # rejects, and every setting (key, dictionary...) would silently go back to defaults
                data = json.loads(SETTINGS_FILE.read_text("utf-8-sig"))
                base = Settings()
                for k, v in data.items():
                    if hasattr(base, k) and _same_kind(getattr(base, k), v):
                        setattr(base, k, v)
                _clean_vocab(base)
                return base
            except Exception:
                pass
        return Settings()

    def save(self) -> None:
        with self._lock:
            tmp = SETTINGS_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self.s), indent=2, ensure_ascii=False), "utf-8")
            tmp.replace(SETTINGS_FILE)


# Kept by "Reset to defaults": the API key, your words and per-app styles are yours, not preferences.
RESET_KEEP = ("groq_api_key", "onboarded", "tips_dismissed", "dictionary", "replacements", "snippets",
              "styles", "custom_apps")


def reset_to_defaults(s: Settings) -> list[str]:
    """Put every Settings-page preference back to its default, in place (RESET_KEEP is left alone).
    Returns the names of the settings that actually changed."""
    base = Settings()
    changed = []
    for k in asdict(base):
        if k in RESET_KEEP:
            continue
        default = getattr(base, k)
        if getattr(s, k) != default:
            setattr(s, k, default)
            changed.append(k)
    return changed


VOCAB_KEYS = ("dictionary", "replacements", "snippets")


def export_vocab(s: Settings) -> str:
    """Dictionary words, replacements and snippets as a JSON backup (nothing else from settings)."""
    data = {"utter_vocab": 1, "dictionary": list(s.dictionary),
            "replacements": dict(s.replacements), "snippets": dict(s.snippets)}
    return json.dumps(data, indent=2, ensure_ascii=False)


def import_vocab(s: Settings, text: str) -> dict:
    """Merge a JSON backup into settings (existing entries are kept, same keys get the file's value).
    Returns how many entries were added/updated per section. Raises ValueError on a bad file."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Not a valid JSON file ({e.msg}).") from None
    if not isinstance(data, dict) or not any(k in data for k in VOCAB_KEYS):
        raise ValueError("This file has no dictionary, replacements or snippets.")
    words = data.get("dictionary", [])
    reps = data.get("replacements", {})
    snips = data.get("snippets", {})
    if not isinstance(words, list) or not isinstance(reps, dict) or not isinstance(snips, dict):
        raise ValueError("This file isn't in Utter's format.")
    counts = {k: 0 for k in VOCAB_KEYS}
    # case-insensitive: "openai" next to "OpenAI" would fight over the spelling, so the existing one stays
    have = {str(w).strip().casefold() for w in s.dictionary}
    for w in words:
        w = (_as_text(w) or "").strip()   # null / true / lists in the file are skipped, not added as "None"
        if w and w.casefold() not in have:
            s.dictionary.append(w)
            have.add(w.casefold())
            counts["dictionary"] += 1
    for key, target in (("replacements", s.replacements), ("snippets", s.snippets)):
        for a, b in (reps if key == "replacements" else snips).items():
            a, b = str(a).strip(), _as_text(b)
            if a and b is not None and b.strip() and target.get(a) != b:
                target[a] = b
                counts[key] += 1
    return counts


settings = SettingsStore()
