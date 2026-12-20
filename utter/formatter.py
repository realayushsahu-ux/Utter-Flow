"""Turns raw speech text into clean, ready-to-send text."""
from __future__ import annotations

import re
from datetime import datetime

# "mm" right after a number is millimetres ("a 10 mm bolt", "a 10-mm bolt"), not a filler.
# "uh-huh" and "mm-hmm" come first, or "uh" / "mm" would match alone and leave "-huh" / "-hmm" behind.
# "uh-oh", "ah-ha" and "nuh-uh" are real words, so no part of them is dropped.
FILLERS = (r"\b(?<!nuh-)(?:uh-huh|mm+-h*m+|u+m+|u+h+m*|e+r+m+|a+h+|h+m+|(?<!\d[ -])mm+)\b"
           r"(?!-(?:oh|ha)\b)")
_FILLER_RE = re.compile(r"[,\s]*" + FILLERS + r"[,.]?", re.IGNORECASE)
# "delete that" is also everyday speech ("can you delete that file?", "please delete that."), so it is
# only a command when it stands alone between punctuation: "Meet at 5. Delete that. Meet at 6."
_SCRATCH_RE = re.compile(r"[,.]?\s*\bscratch that\b[,.!]?"
                         r"|(?:^|[,.]|(?<=[!?…]))\s*\bdelete that\b(?:[,.!]|\s*$)", re.IGNORECASE)
# "a new line of shoes", "read the next line" or "add a bullet point about pricing" talk about a line,
# so after one of these words it is not a command. A capital "A" only counts at the start of a sentence:
# "Take option A new line" is still a command.
_NOT_A_THING = (r"(?<!\b(?-i:a) )(?<!^A )(?<![.!?] A )(?<!\ban )(?<!\bthe )(?<!\bmy )(?<!\bour )(?<!\byour )"
                r"(?<!\beach )(?<!\bevery )")
_NEWPARA_RE = re.compile(r"[,.]?\s*\b" + _NOT_A_THING + r"(?:new|(?<!\bek )naya) paragraph\b[,.]?\s*", re.IGNORECASE)
_NEWLINE_RE = re.compile(r"[,.]?\s*\b" + _NOT_A_THING + r"(?:new line|next line|(?<!\bek )na(?:yi|i|yee) line)\b[,.]?\s*", re.IGNORECASE)
# "bullet point" starts a "- " list line; a preceding "new line" merges into it
_BULLET_RE = re.compile(r"\n?[ \t]*,?[ \t]*\b" + _NOT_A_THING + r"bullet point\b[,.:]?[ \t]*", re.IGNORECASE)
_SENT_END = re.compile(r"(?<=[.!?])\s+")
# "add a comma here", "came to a full stop" and "comma-separated" talk about the mark, so they stay words
_SPOKEN_PUNCT = [
    (re.compile(r"\s*[,.!?]?\s*\b" + _NOT_A_THING + r"(?:" + words + r")\b(?!-)[,.!?]?", re.IGNORECASE), mark)
    for words, mark in (
        (r"question mark", "? "),
        (r"exclamation (?:mark|point)", "! "),
        (r"full stop", ". "),
        (r"comma", ", "),
    )
]

# Hinglish spelling tidy-up: Whisper writes the same Hindi word many ways.
# Only words that are never English are listed; "haan ji", "hain", "main" stay as they are.
HINGLISH_SPELLINGS = {
    "nahin": "nahi", "nahee": "nahi", "nehi": "nahi",
    "achchha": "accha", "achha": "accha", "acha": "accha",
    "thik": "theek", "theekh": "theek",
    "bohot": "bahut", "bahot": "bahut", "bohut": "bahut",
    "kyon": "kyun", "kyaa": "kya",
    "abhee": "abhi", "bhee": "bhi",
    "kuchh": "kuch", "chahie": "chahiye", "tumhen": "tumhe",
}
_HINGLISH_RE = re.compile(r"(?<!\w)(" + "|".join(sorted(HINGLISH_SPELLINGS, key=len, reverse=True)) + r")(?!\w)",
                          re.IGNORECASE)


def apply_hinglish_spellings(text: str) -> str:
    """'nahin yaar, bohot accha' -> 'nahi yaar, bahut accha' (keeps a leading capital)."""
    def fix(m: re.Match) -> str:
        word = m.group(1)
        new = HINGLISH_SPELLINGS[word.lower()]
        return new[0].upper() + new[1:] if word[0].isupper() else new
    return _HINGLISH_RE.sub(fix, text)


def _drop_filler(m: re.Match) -> str:
    # "him, um. Then" -> "him. Then": a full stop after the filler still ends the sentence,
    # unless the sentence already ended before it ("Hello. Um. I think")
    if m.group().endswith("."):
        before = m.string[: m.start()].rstrip()
        if before and before[-1] not in ".!?":
            return ". "
    return " "


# words people repeat on purpose ("bye bye", Hinglish "dheere dheere" = slowly), never stutters
KEEP_REPEATED = frozenset({
    "bye", "ha", "knock", "night",
    "dheere", "kabhi", "alag", "jaldi", "thoda", "saath", "baar", "ghar", "sach",
    "chhote", "bade", "apne", "kya", "kaun", "kahan", "haan",
})


def _drop_stutter(m: re.Match) -> str:
    return m.group() if m.group(1).lower() in KEEP_REPEATED else m.group(1)


def remove_fillers(text: str) -> str:
    out = _FILLER_RE.sub(_drop_filler, text)
    # "the the" -> "the", but repeated numbers are real ("PIN 1 1 2 2", "9 9 9"),
    # and so are repeats like "bye bye" or "kabhi kabhi"
    out = re.sub(r"\b(\w*[^\W\d]\w*)( \1\b)+", _drop_stutter, out, flags=re.IGNORECASE)
    return out


def apply_scratch(text: str) -> str:
    """'I'll be there at 5. Scratch that. I'll be there at 6.' -> 'I'll be there at 6.'"""
    while True:
        m = _SCRATCH_RE.search(text)
        if not m:
            return text
        before, after = text[: m.start()], text[m.end():]
        parts = _SENT_END.split(before.strip())
        kept = " ".join(parts[:-1]) if len(parts) > 1 else ""
        text = (kept + " " + after.lstrip()).strip()


def apply_spoken_punctuation(text: str) -> str:
    """'hello comma how are you question mark' -> 'hello, how are you?'"""
    for rx, mark in _SPOKEN_PUNCT:
        text = rx.sub(mark, text)
    return text


# a capital later in the word ("iPhone", "eBay", "AI", "OpenAI"): its case is its own,
# so the start of a sentence never changes it
_OWN_CASE = r"(?!\w\w*[A-Z])"


def apply_newlines(text: str) -> str:
    text = _NEWPARA_RE.sub("\n\n", text)
    text = _NEWLINE_RE.sub("\n", text)
    text = _BULLET_RE.sub("\n- ", text)
    # capitalise the start of each new line (and of each bullet)
    return re.sub(r"(\n+(?:- )?)" + _OWN_CASE + r"([a-z])", lambda m: m.group(1) + m.group(2).upper(), text)


def apply_replacements(text: str, replacements: dict) -> str:
    """Apply every rule in one pass (longest first), so the text one rule puts in
    ("colour" -> "color") is never changed again by another rule ("color" -> "colour")."""
    items = [(w.strip(), r) for w, r in sorted(replacements.items(), key=lambda kv: -len(kv[0])) if w.strip()]
    if not items:
        return text
    rx = re.compile(r"(?<!\w)(?:" + "|".join("(" + re.escape(w) + ")" for w, _r in items) + r")(?!\w)",
                    re.IGNORECASE)
    # a function, not a string, so backslashes in the user's text (C:\notes) stay literal
    return rx.sub(lambda m: items[m.lastindex - 1][1], text)


def apply_dictionary_case(text: str, words: list) -> str:
    """Force the exact spelling/case of dictionary words (e.g. 'openai' -> 'OpenAI').
    One pass, longest word first, so a short word ("JS") never re-cases a longer one ("Next.js")."""
    items = sorted(dict.fromkeys(w.strip() for w in words if w.strip()), key=len, reverse=True)
    if not items:
        return text
    rx = re.compile(r"(?<!\w)(?:" + "|".join("(" + re.escape(w) + ")" for w in items) + r")(?!\w)",
                    re.IGNORECASE)
    return rx.sub(lambda m: items[m.lastindex - 1], text)


_SNIPPET_VAR_RE = re.compile(r"\{(date|time|day)\}", re.IGNORECASE)


def fill_snippet_vars(text: str, now: datetime | None = None) -> str:
    """Fill {date}, {time} and {day} in a snippet; other braces are left alone."""
    if "{" not in text:
        return text
    now = now or datetime.now()
    values = {
        "date": f"{now.day} {now:%B %Y}",                            # 8 December 2026
        "time": f"{now.hour % 12 or 12}:{now:%M} {'AM' if now.hour < 12 else 'PM'}",
        "day": f"{now:%A}",                                          # Tuesday
    }
    return _SNIPPET_VAR_RE.sub(lambda m: values[m.group(1).lower()], text)


def match_snippet(text: str, snippets: dict) -> str | None:
    norm = re.sub(r"[^\w\s]", "", text).strip().lower()
    for trigger, expansion in snippets.items():
        if norm == re.sub(r"[^\w\s]", "", trigger).strip().lower():
            return fill_snippet_vars(expansion)
    return None


def expand_inline_snippets(text: str, snippets: dict) -> str:
    """Expand every snippet trigger in one pass (longest trigger first), so the text a snippet
    puts in ("demo@example.com") is never expanded again by another trigger ("example")."""
    items = [(t.strip(), e) for t, e in sorted(snippets.items(), key=lambda kv: -len(kv[0])) if t.strip()]
    if not items:
        return text
    rx = re.compile(r"(?<!\w)(?:" + "|".join("(" + re.escape(t) + ")" for t, _e in items) + r")(?!\w)",
                    re.IGNORECASE)
    return rx.sub(lambda m: fill_snippet_vars(items[m.lastindex - 1][1]), text)


# a dot right after "i.e", "e.g", "a.m", "p.m", "etc" or "vs" ends the abbreviation, not the sentence
_NOT_ABBR = (r"(?<!\b[iI]\.[eE])(?<!\b[eE]\.[gG])(?<!\b[aApP]\.[mM])"
             r"(?<!\b[eE][tT][cC])(?<!\b[vV][sS])")
# a full stop that ends a sentence: not part of "...", a decimal ("3.5") or "i.e." / "p.m."
_FULL_STOP_RE = re.compile(r"(?<!\.)" + _NOT_ABBR + r"\.(?=\s|$)")


# a typed smiley (":)", ";-)", ":D"), e.g. from a replacement "smiley" -> ":)"; not "://" or ":(a)"
_SMILEY = r"[:;]-?[()DPp/|](?![\w/])"


def tidy(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    # a dot that starts a word (".NET", ".env", ".5") belongs to it, so its space stays, like the one before a smiley
    text = re.sub(r"\s+(?!" + _SMILEY + r")([,!?;:]|\.(?!\w))", r"\1", text)
    # "hi,there" gets its space, but a closing quote or bracket stays on the comma ('"Ship it," she said')
    text = re.sub(r"(?!(?<!\S)" + _SMILEY + r")([,;])(?=[^\s\d])(?![\"'”’)\]]+(?:[\s.,!?;:]|$))", r"\1 ", text)
    text = re.sub(r",\s*([!?]|\.(?!\w))", r"\1", text)
    text = re.sub(r"^(?:[,\s]|\.(?!\w)|(?<=[,.])\.)+", "", text)
    # "i.e.", "e.g.", "a.m."/"p.m.", "etc.", "vs." and a pause "..." are not sentence ends, so the next word keeps its case
    text = re.sub(_NOT_ABBR + r"(?<!\.\.)([.!?])\s+" + _OWN_CASE + r"([a-z])",
                  lambda m: m.group(1) + " " + m.group(2).upper(), text)
    text = re.sub(r"\bi\b(?!\.e\.)", "I", text)
    text = re.sub(r"\bi'(m|ll|ve|d)\b", lambda m: "I'" + m.group(1), text)
    text = text.strip()
    if text and text[0].islower() and re.match(_OWN_CASE, text):
        text = text[0].upper() + text[1:]
    return text


def apply_style(text: str, style: str) -> str:
    if not text:
        return text
    if style == "casual":
        # keep caps, drop the final period of short messages
        # (decimals like "3.5" and abbreviations like "p.m." don't count as full stops)
        stops = list(_FULL_STOP_RE.finditer(text))
        if len(stops) == 1 and stops[0].end() == len(text):
            text = text[:-1]
    elif style == "very_casual":
        # lowercase the start of the text, of each sentence and of each new line
        # (before the stops go, so "Done. See you" -> "done see you", not "done See you")
        text = re.sub(r"(^|" + _NOT_ABBR + r"[.!?]\s+|\n)" + _OWN_CASE + r"(\w)",
                      lambda m: m.group(1) + m.group(2).lower(), text)
        # no full stops (also after a number: "at 5."), but keep decimals and "i.e." / "p.m."
        text = _FULL_STOP_RE.sub("", text)
        text = text.replace("!", "")
    return text.strip()


_FILLER_ANY = re.compile(FILLERS, re.IGNORECASE)
# self-corrections the AI would resolve ("at 5, no wait, 6"), English and Hinglish
_CORRECTION_RE = re.compile(
    r"\b(?:wait|actually|i mean|sorry|scratch that|delete that|rather|no no|matlab|nahi nahi)\b",
    re.IGNORECASE)
# a repeated word ("I I think"); repeated numbers ("PIN 1 1 2 2") are real, not stutters
_STUTTER_RE = re.compile(r"\b(\w*[^\W\d]\w*)[\s,]+\1\b", re.IGNORECASE)
CLEAN_MAX_WORDS = 12


def already_clean(raw: str) -> bool:
    """True when the speech text is short and needs no AI cleanup: a single tidy sentence
    with no fillers, stutters or self-corrections. Skipping the AI call saves a round trip."""
    text = raw.strip()
    if not text or len(text.split()) > CLEAN_MAX_WORDS:
        return False
    if not text[0].isupper() or text[-1] not in ".?!":
        return False
    if _FILLER_ANY.search(text) or _CORRECTION_RE.search(text):
        return False
    # "Bye bye." or "Dheere dheere chalo." repeat a word on purpose, so they are not stutters
    return not any(m.group(1).lower() not in KEEP_REPEATED for m in _STUTTER_RE.finditer(text))


def format_text(raw: str, s, style: str = "formal") -> str:
    text = raw.strip()
    if not text:
        return ""
    snip = match_snippet(text, s.snippets)
    if snip is not None:
        return snip
    if getattr(s, "spoken_punctuation", False):
        text = apply_spoken_punctuation(text)  # before scratch, so "full stop" ends a sentence
    if s.voice_commands:
        text = apply_scratch(text)
    if s.remove_fillers:
        text = remove_fillers(text)
    if s.voice_commands:
        text = apply_newlines(text)
    if getattr(s, "hinglish_spellings", False):
        text = apply_hinglish_spellings(text)  # before replacements, so the user's own rules win
    text = apply_replacements(text, s.replacements)
    text = apply_dictionary_case(text, s.dictionary)
    text = apply_style(tidy(text), style)
    # snippets last so links/emails inside them are never re-punctuated
    return expand_inline_snippets(text, s.snippets)
