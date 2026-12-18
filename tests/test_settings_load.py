"""A damaged or hand-edited settings.json must not crash Utter: wrong-type values fall back to defaults."""
import json

from utter import config


def _load(tmp_path, monkeypatch, data):
    f = tmp_path / "settings.json"
    f.write_text(json.dumps(data), "utf-8")
    monkeypatch.setattr(config, "SETTINGS_FILE", f)
    return config.SettingsStore().s


def test_wrong_types_fall_back_to_defaults(tmp_path, monkeypatch):
    s = _load(tmp_path, monkeypatch, {
        "styles": None, "dictionary": "Kubernetes", "sounds": "yes",
        "max_record_minutes": True, "hotkey": 5, "replacements": ["a", "b"]})
    base = config.Settings()
    assert s.styles == base.styles
    assert s.dictionary == []
    assert s.sounds is True
    assert s.max_record_minutes == base.max_record_minutes
    assert s.hotkey == base.hotkey
    assert s.replacements == {}


def test_valid_values_are_kept(tmp_path, monkeypatch):
    s = _load(tmp_path, monkeypatch, {
        "styles": {"work": "casual"}, "dictionary": ["Kubernetes"], "sounds": False,
        "max_record_minutes": 10.0, "hotkey": "ctrl+alt", "unknown_key": 1})
    assert s.styles == {"work": "casual"}
    assert s.dictionary == ["Kubernetes"]
    assert s.sounds is False
    assert s.max_record_minutes == 10.0
    assert s.hotkey == "ctrl+alt"
    assert not hasattr(s, "unknown_key")


def test_not_a_dict_gives_defaults(tmp_path, monkeypatch):
    s = _load(tmp_path, monkeypatch, ["not", "settings"])
    assert s == config.Settings()


def test_numbers_in_vocab_become_text(tmp_path, monkeypatch):
    s = _load(tmp_path, monkeypatch, {
        "dictionary": ["Kubernetes", 42, None, True, {"x": 1}],
        "replacements": {"one": 1, "bad": None, "cloud code": "Claude Code"},
        "snippets": {"my pin": 1234, "rate": 2.5, "list": ["a"]}})
    assert s.dictionary == ["Kubernetes", "42"]
    assert s.replacements == {"one": "1", "cloud code": "Claude Code"}
    assert s.snippets == {"my pin": "1234", "rate": "2.5"}
    # dictation with these settings must not crash
    from utter import formatter
    assert formatter.format_text("my pin", s) == "1234"
    assert formatter.format_text("say one now", s, "casual") == "Say 1 now"


def test_hand_typed_custom_apps_are_cleaned(tmp_path, monkeypatch):
    s = _load(tmp_path, monkeypatch, {"custom_apps": {
        "work": "Figma.exe", "personal": ["DemoChat", "demochat.exe", 7, None, "  "],
        "email": None, "nowhere": ["demoapp"]}})
    assert s.custom_apps == {"work": ["figma"], "personal": ["demochat"], "email": []}
    from utter.system import categorize
    assert categorize("figma", "", s.custom_apps) == "work"
    assert categorize("fig", "", s.custom_apps) == "other"   # not a substring match inside "figma"


def test_hand_typed_command_presets_are_text(tmp_path, monkeypatch):
    s = _load(tmp_path, monkeypatch, {"command_presets": {
        "shorter": "Make this shorter.", "rate it": 5, "broken": None, "list": ["a"]}})
    assert s.command_presets == {"shorter": "Make this shorter.", "rate it": "5"}
    from utter import ai
    assert ai.expand_preset("Rate it.", s.command_presets) == "5"
    assert ai.expand_preset("Broken.", s.command_presets) == "Broken."


def test_hand_typed_styles_are_cleaned(tmp_path, monkeypatch):
    s = _load(tmp_path, monkeypatch, {"styles": {
        "personal": "Very Casual", "work": " Casual ", "email": "very-casual", "other": "fancy",
        "extra": None}})
    assert s.styles == {"personal": "very_casual", "work": "casual", "email": "very_casual"}
    from utter import formatter
    assert formatter.format_text("see you soon", s, s.styles["personal"]) == "see you soon"
    assert formatter.format_text("see you soon", s, s.styles.get("other", "formal")) == "See you soon"


def test_hand_typed_language_is_cleaned(tmp_path, monkeypatch):
    from utter import transcriber
    s = _load(tmp_path, monkeypatch, {"language": " EN "})
    assert s.language == "en"
    assert transcriber.whisper_lang(s) == "en"
    s = _load(tmp_path, monkeypatch, {"language": "Hinglish"})
    assert transcriber.whisper_lang(s) == "hi"
    s = _load(tmp_path, monkeypatch, {"language": "  "})
    assert s.language == "hinglish"


def test_only_hindi_and_english_are_supported(tmp_path, monkeypatch):
    from utter import transcriber
    from utter.ui.main_window import LANGUAGES
    assert [k for k, _ in LANGUAGES] == ["hinglish", "en"]
    for old in ("auto", "hi", "fr", "ur", "zh"):          # choices older versions offered
        s = _load(tmp_path, monkeypatch, {"language": old})
        assert s.language == "hinglish"
        assert transcriber.whisper_lang(s) == "hi"


def test_hand_typed_choices_are_cleaned(tmp_path, monkeypatch):
    # "Groq" must still mean the Groq engine, not silently fall back to slow local transcription
    s = _load(tmp_path, monkeypatch, {"engine": " Groq ", "ai_provider": "OLLAMA", "pill_position": "Top"})
    assert (s.engine, s.ai_provider, s.pill_position) == ("groq", "ollama", "top")
    # unknown words fall back to the defaults
    s = _load(tmp_path, monkeypatch, {"engine": "cloud", "ai_provider": "", "pill_position": "left"})
    base = config.Settings()
    assert (s.engine, s.ai_provider, s.pill_position) == (base.engine, base.ai_provider, base.pill_position)


def test_hand_typed_key_and_model_names_are_trimmed(tmp_path, monkeypatch):
    # a newline or space around the key would make the Authorization header invalid
    s = _load(tmp_path, monkeypatch, {"groq_api_key": " gsk_demo123\n", "groq_model": " whisper-large-v3 ",
                                      "ollama_model": "llama3.2:3b\n"})
    assert (s.groq_api_key, s.groq_model, s.ollama_model) == ("gsk_demo123", "whisper-large-v3", "llama3.2:3b")
    # a blank key means "no key"; blank model names fall back to the defaults
    s = _load(tmp_path, monkeypatch, {"groq_api_key": "   ", "groq_model": " ", "ollama_model": ""})
    base = config.Settings()
    assert s.groq_api_key == ""
    assert (s.groq_model, s.ollama_model) == (base.groq_model, base.ollama_model)


def test_file_saved_with_a_bom_is_still_read(tmp_path, monkeypatch):
    # Notepad's "UTF-8 with BOM" or PowerShell's Out-File puts a BOM in front of the JSON
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"dictionary": ["Kubernetes", "दिल्ली"], "sounds": False}, ensure_ascii=False), "utf-8-sig")
    monkeypatch.setattr(config, "SETTINGS_FILE", f)
    store = config.SettingsStore()
    assert store.s.dictionary == ["Kubernetes", "दिल्ली"]
    assert store.s.sounds is False
    # saving writes plain UTF-8 again, and it loads the same
    store.save()
    assert not f.read_bytes().startswith(b"\xef\xbb\xbf")
    assert config.SettingsStore().s == store.s
