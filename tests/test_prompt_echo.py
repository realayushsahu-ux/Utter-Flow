from types import SimpleNamespace

from utter.transcriber import ENGLISH_HINT, HINGLISH_HINT, _prompt, is_hallucination


def _s(dictionary=(), replacements=None, language="hinglish"):
    return SimpleNamespace(dictionary=list(dictionary), replacements=replacements or {}, language=language)


def test_whole_prompt_echo_is_hallucination():
    s = _s(["Kubernetes", "Zentrix"], {"kubectl": "Kube Control"})
    assert is_hallucination(_prompt(s), s)
    assert is_hallucination(_prompt(_s(language="en")), _s(language="en"))


def test_partial_word_list_echo_is_hallucination():
    s = _s(["Kubernetes", "Zentrix"])
    assert is_hallucination(HINGLISH_HINT + " Utter, Kubernetes", s)
    assert is_hallucination("  " + ENGLISH_HINT.upper() + " utter.  ", s)


def test_real_speech_after_hint_is_kept():
    s = _s(["Kubernetes"])
    assert not is_hallucination(HINGLISH_HINT + " Kubernetes deploy kar do.", s)
    assert not is_hallucination(HINGLISH_HINT + " I'll call you later.", s)
    assert not is_hallucination("Kubernetes, Utter.", s)


def test_without_settings_only_known_phrases():
    assert is_hallucination("Thanks for watching!")
    assert not is_hallucination(_prompt(_s(["Kubernetes"])))
