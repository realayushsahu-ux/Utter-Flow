"""Unit tests for utter.formatter (demo text only)."""
from types import SimpleNamespace

import pytest

from utter import formatter as f


def settings(**over):
    base = dict(
        snippets={"my link": "https://example.com/demo?a=1", "sig": "Best, Demo Team"},
        voice_commands=True,
        remove_fillers=True,
        replacements={"gonna": "going to"},
        dictionary=["OpenAI"],
    )
    base.update(over)
    return SimpleNamespace(**base)


# --- fillers -------------------------------------------------------------

def test_fillers_removed():
    assert f.format_text("um so I was uh thinking we should go", settings()) == \
        "So I was thinking we should go"


def test_repeated_word_collapsed():
    assert f.format_text("the the cat sat", settings()) == "The cat sat"


def test_repeated_numbers_are_kept():
    assert f.format_text("the code is 1 1 2 2", settings()) == "The code is 1 1 2 2"
    assert f.remove_fillers("call 9 9 9 now now") == "call 9 9 9 now"


def test_intended_repeats_are_kept():
    assert f.remove_fillers("ok bye bye") == "ok bye bye"
    assert f.remove_fillers("Ha ha ha that was fun") == "Ha ha ha that was fun"
    assert f.remove_fillers("dheere dheere chalo, kabhi kabhi aana") == "dheere dheere chalo, kabhi kabhi aana"
    # a real stutter next to them is still fixed
    assert f.remove_fillers("the the train left, bye bye") == "the train left, bye bye"


def test_fillers_kept_when_disabled():
    out = f.format_text("um hello", settings(remove_fillers=False))
    assert out.lower().startswith("um")


def test_filler_before_full_stop_keeps_the_stop():
    assert f.format_text("I will call him, um. Then we leave.", settings()) == \
        "I will call him. Then we leave."
    assert f.format_text("So we agreed uh.", settings()) == "So we agreed."
    # the sentence already ended before the filler: no extra stop
    assert f.format_text("Hello. Um. I think so.", settings()) == "Hello. I think so."
    assert f.format_text("Um. Hi there.", settings()) == "Hi there."


def test_filler_regex_does_not_eat_real_words():
    assert f.remove_fillers("umbrella and hmmm").startswith("umbrella")


def test_millimetres_after_a_number_are_kept():
    assert f.format_text("use a 10 mm bolt, mm, and a 5mm washer", settings()) == \
        "Use a 10 mm bolt and a 5mm washer"
    assert f.already_clean("Use a 10 mm bolt.")
    assert not f.already_clean("Mm I think so.")


def test_uh_huh_is_removed_whole():
    # "uh" alone must not match first and leave "-huh" behind
    assert f.format_text("Uh-huh, that works.", settings()) == "That works."
    assert f.format_text("okay uh-huh sounds good", settings()) == "Okay sounds good"
    assert not f.already_clean("Uh-huh that works.")


def test_mm_hmm_is_removed_whole():
    assert f.format_text("Mm-hmm. I agree with that.", settings()) == "I agree with that."
    assert f.format_text("okay mm-hmm sounds good", settings()) == "Okay sounds good"
    assert not f.already_clean("Mm-hmm I agree.")


def test_hyphenated_words_are_not_cut_by_fillers():
    for text in ("Uh-oh, the build broke.", "Ah-ha, found it.", "Nuh-uh, not today.", "Use a 10-mm bolt."):
        assert f.format_text(text, settings()) == text
        assert f.already_clean(text)


# --- scratch that --------------------------------------------------------

def test_scratch_that_drops_previous_sentence():
    raw = "I'll be there at 5. Scratch that. I'll be there at 6."
    assert f.format_text(raw, settings()) == "I'll be there at 6."


def test_delete_that_keeps_earlier_sentences():
    raw = "Hi team. The demo is Monday. Delete that. The demo is Tuesday."
    assert f.format_text(raw, settings()) == "Hi team. The demo is Tuesday."


@pytest.mark.parametrize("raw", [
    "Can you delete that file?",
    "The demo is Monday. Please delete that old photo.",
    "The demo is Monday. Delete that old photo.",
    "Please don't delete that.",
    "Should I delete that?",
])
def test_delete_that_inside_a_sentence_is_kept(raw):
    assert f.format_text(raw, settings()) == raw


@pytest.mark.parametrize("raw, out", [
    ("Meet at 5, delete that, meet at 6.", "Meet at 6."),
    ("Is it Monday? Delete that. Is it Tuesday?", "Is it Tuesday?"),
    ("Hi team. The demo is Monday. Delete that", "Hi team."),
    ("Delete that. The demo is Tuesday.", "The demo is Tuesday."),
])
def test_delete_that_on_its_own_is_a_command(raw, out):
    assert f.format_text(raw, settings()) == out


def test_scratch_ignored_without_voice_commands():
    out = f.format_text("Hello. Scratch that.", settings(voice_commands=False))
    assert "Scratch that" in out


# --- new line / new paragraph -------------------------------------------

def test_new_line_and_paragraph():
    assert f.format_text("hello new line world new paragraph bye", settings()) == \
        "Hello\nWorld\n\nBye"


def test_next_line_alias():
    assert f.apply_newlines("one next line two") == "one\nTwo"


@pytest.mark.parametrize("raw", [
    "We launched a new line of shoes.",
    "A new line of shoes is out. A new line of bags is next.",
    "Please read the next line carefully.",
    "Start the new paragraph with a quote.",
    "Add a bullet point about pricing.",
    "Put a comma after each bullet point.",
])
def test_line_words_inside_a_sentence_are_kept(raw):
    assert f.format_text(raw, settings()) == raw


@pytest.mark.parametrize("raw, out", [
    ("Take option A new line take option B", "Take option A\nTake option B"),
    ("Send the demo, new line, call the team", "Send the demo\nCall the team"),
    ("Hi team. New paragraph. The demo is Monday.", "Hi team\n\nThe demo is Monday."),
])
def test_line_words_on_their_own_are_commands(raw, out):
    assert f.format_text(raw, settings()) == out


def test_bullet_point_starts_list_lines():
    out = f.format_text("shopping list. bullet point milk bullet point eggs", settings())
    assert out == "Shopping list.\n- Milk\n- Eggs"


def test_bullet_point_absorbs_whisper_punctuation_and_new_line():
    out = f.format_text("Todo, bullet point, call the demo team. New line bullet point send notes.", settings())
    assert out == "Todo\n- Call the demo team\n- Send notes."  # "new line" eats the "." like before


def test_bullet_point_at_start_and_off_without_voice_commands():
    assert f.format_text("bullet point first item", settings()) == "- First item"
    off = f.format_text("bullet point first item", settings(voice_commands=False))
    assert "bullet point" in off.lower()


# --- replacements & dictionary ------------------------------------------

def test_replacements_and_dictionary_case():
    assert f.format_text("i'm gonna ask openai", settings()) == "I'm going to ask OpenAI"


def test_replacement_respects_word_boundaries():
    assert f.apply_replacements("cat category", {"cat": "dog"}) == "dog category"


def test_longest_replacement_wins():
    reps = {"demo": "X", "demo day": "Launch Day"}
    assert f.apply_replacements("see you at demo day", reps) == "see you at Launch Day"


def test_replacements_apply_in_one_pass():
    # a rule's output is never rewritten by another rule
    assert f.apply_replacements("colour and color", {"colour": "color", "color": "colour"}) == "color and colour"
    reps = {"gm": "good morning team", "team": "squad"}
    assert f.apply_replacements("gm, big day for the team", reps) == "good morning team, big day for the squad"
    assert f.apply_replacements("nothing here", {"  ": "x"}) == "nothing here"


def test_backslashes_in_replacement_and_dictionary_stay_literal():
    # used to crash with "bad escape" (re.sub read the user's text as a template)
    reps = {"demo folder": "D:\\projects\\demo", "group one": "\\1"}
    assert f.apply_replacements("open demo folder", reps) == "open D:\\projects\\demo"
    assert f.apply_replacements("group one", reps) == "\\1"
    assert f.apply_dictionary_case("use c\\d here", ["C\\D"]) == "use C\\D here"


def test_dictionary_case_applies_in_one_pass():
    # a short word never re-cases the inside of a longer one, whatever the list order
    for words in (["Next.js", "JS"], ["JS", "Next.js"]):
        assert f.apply_dictionary_case("built with next.js and plain js", words) == \
            "built with Next.js and plain JS"
    assert f.apply_dictionary_case("asp.net or .net", ["NET", "ASP.NET"]) == "ASP.NET or .NET"
    assert f.apply_dictionary_case("nothing here", ["  ", ""]) == "nothing here"


# --- snippets ------------------------------------------------------------

def test_whole_text_snippet():
    assert f.format_text("Sig.", settings()) == "Best, Demo Team"


def test_inline_snippet_url_stays_intact():
    assert f.format_text("check my link please", settings()) == \
        "Check https://example.com/demo?a=1 please"


def test_inline_snippet_expansion_is_not_expanded_again():
    snips = {"my email": "demo@example.com", "example": "https://demo.test"}
    assert f.expand_inline_snippets("send to my email or see example", snips) == \
        "send to demo@example.com or see https://demo.test"


def test_inline_snippet_longest_trigger_wins():
    snips = {"sig": "Short", "sig long": "Long Demo"}
    assert f.expand_inline_snippets("Sig long and SIG", snips) == "Long Demo and Short"


def test_match_snippet_none():
    assert f.match_snippet("nothing here", {"sig": "x"}) is None


# --- URLs / emails -------------------------------------------------------

@pytest.mark.parametrize("token", [
    "demo@example.com",
    "https://example.com/path?x=1&y=2",
    "example.org",
])
def test_urls_and_emails_untouched(token):
    out = f.format_text(f"send it to {token} today", settings())
    assert token in out


# --- styles --------------------------------------------------------------

def test_formal_keeps_punctuation():
    assert f.format_text("sounds good", settings(), "formal") == "Sounds good"
    assert f.format_text("Sounds good.", settings(), "formal") == "Sounds good."


def test_casual_drops_single_final_period():
    assert f.format_text("Sounds good.", settings(), "casual") == "Sounds good"
    assert f.format_text("Sounds good. See you.", settings(), "casual") == \
        "Sounds good. See you."


def test_very_casual_lowercase_no_stops():
    out = f.format_text("Sounds good! See you soon.", settings(), "very_casual")
    assert out[0] == "s"
    assert "." not in out and "!" not in out


def test_very_casual_lowercases_each_new_line():
    assert f.apply_style("Hello there.\nSee you soon.", "very_casual") == "hello there\nsee you soon"
    assert f.apply_style("Ok.\n\nNext part.", "very_casual") == "ok\n\nnext part"


def test_very_casual_only_exclamation_does_not_crash():
    assert f.apply_style("!", "very_casual") == ""
    assert f.apply_style("Wow!!", "very_casual") == "wow"


def test_very_casual_lowercases_every_sentence():
    assert f.apply_style("Sounds good. See you soon.", "very_casual") == "sounds good see you soon"
    assert f.apply_style("Done! Call me later.", "very_casual") == "done call me later"
    assert f.apply_style("Really? Yes.", "very_casual") == "really? yes"


def test_very_casual_keeps_ie_and_eg():
    assert f.apply_style("Bring snacks, e.g. chips. Then go.", "very_casual") == \
        "bring snacks, e.g. chips then go"
    assert f.apply_style("Pick one, i.e. the red one.", "very_casual") == "pick one, i.e. the red one"


def test_very_casual_keeps_am_pm():
    assert f.apply_style("See you at 5 p.m. tomorrow.", "very_casual") == "see you at 5 p.m. tomorrow"
    assert f.apply_style("Call me at 9 a.m.", "very_casual") == "call me at 9 a.m."


def test_very_casual_keeps_decimals():
    assert "3.5" in f.apply_style("Version 3.5 is out.", "very_casual")


# --- misc ----------------------------------------------------------------

def test_empty_input():
    assert f.format_text("   ", settings()) == ""


def test_tidy_spacing_and_capital_i():
    assert f.tidy("hello , i think i'm here . then go") == "Hello, I think I'm here. Then go"


# --- spoken punctuation ---------------------------------------------------

def test_spoken_punctuation_off_by_default():
    out = f.format_text("hello comma world", settings())
    assert "comma" in out


def test_spoken_punctuation_words_become_marks():
    s = settings(spoken_punctuation=True)
    assert f.format_text("hello comma how are you question mark", s) == "Hello, how are you?"
    assert f.format_text("we won exclamation mark see you soon full stop", s) == "We won! See you soon."


def test_spoken_punctuation_absorbs_whisper_punctuation():
    s = settings(spoken_punctuation=True)
    assert f.format_text("Hello, comma, how are you? Question mark.", s) == "Hello, how are you?"


@pytest.mark.parametrize("raw", [
    "Add a comma after the name.",
    "The car came to a full stop.",
    "Put the question mark at the end.",
    "End it with an exclamation mark.",
    "Every exclamation mark in your draft can go.",
    "Send me comma-separated values.",
])
def test_spoken_punctuation_words_inside_a_sentence_are_kept(raw):
    assert f.format_text(raw, settings(spoken_punctuation=True)) == raw


def test_spoken_punctuation_after_option_a_is_still_a_mark():
    s = settings(spoken_punctuation=True)
    assert f.format_text("take option A comma not option B full stop", s) == "Take option A, not option B."


def test_spoken_punctuation_does_not_touch_other_words():
    s = settings(spoken_punctuation=True)
    assert f.format_text("the commander made a remark", s) == "The commander made a remark"


def test_spoken_full_stop_works_with_scratch_that():
    s = settings(spoken_punctuation=True)
    out = f.format_text("see you at five full stop scratch that see you at six full stop", s)
    assert out == "See you at six."


# --- Hinglish spellings --------------------------------------------------

def test_hinglish_spellings_off_by_default():
    assert f.format_text("nahin yaar bohot thik hai", settings()) == "Nahin yaar bohot thik hai"


def test_hinglish_spellings_tidied():
    s = settings(hinglish_spellings=True)
    assert f.format_text("nahin yaar, bohot thik hai", s) == "Nahi yaar, bahut theek hai"


def test_hinglish_spellings_keep_capital_and_haan_ji():
    s = settings(hinglish_spellings=True)
    assert f.format_text("haan ji. Achha, kyon nahee", s) == "Haan ji. Accha, kyun nahi"


def test_hinglish_spellings_leave_other_words_alone():
    s = settings(hinglish_spellings=True)
    # "main", "hain" and "nai" (new) are real words, and parts of longer words are never touched
    assert f.format_text("main nai gaadi le rahe hain, thikana dekho", s) == \
        "Main nai gaadi le rahe hain, thikana dekho"


def test_user_replacement_wins_over_hinglish_map():
    s = settings(hinglish_spellings=True, replacements={"nahi": "nahin ji"})
    assert f.format_text("bilkul nahin", s) == "Bilkul nahin ji"


def test_tidy_keeps_ie_and_eg_lowercase():
    assert f.tidy("use a short name, i.e. something easy") == "Use a short name, i.e. something easy"
    assert f.tidy("bring snacks, e.g. chips and fruit") == "Bring snacks, e.g. chips and fruit"
    assert f.tidy("i think so. then i left") == "I think so. Then I left"


def test_tidy_does_not_capitalise_after_am_pm():
    assert f.tidy("see you at 5 p.m. tomorrow") == "See you at 5 p.m. tomorrow"
    assert f.tidy("the call is at 9 A.M. sharp. bring notes") == "The call is at 9 A.M. sharp. Bring notes"


def test_tidy_does_not_capitalise_after_a_pause():
    # Whisper writes "..." for a pause mid-sentence; the next word is not a new sentence
    assert f.tidy("so... i was thinking we could go") == "So... I was thinking we could go"
    assert f.tidy("well... maybe tomorrow. sounds good") == "Well... maybe tomorrow. Sounds good"
    assert f.tidy("I don't know... Maybe later") == "I don't know... Maybe later"


def test_very_casual_drops_stop_after_a_number():
    assert f.apply_style("See you at 5.", "very_casual") == "see you at 5"
    assert f.apply_style("Room 101. See you.", "very_casual") == "room 101 see you"
    assert f.apply_style("Hello. Wait...", "very_casual") == "hello wait..."


def test_casual_drops_final_period_despite_decimals():
    assert f.apply_style("The total is 3.5 lakh.", "casual") == "The total is 3.5 lakh"
    # an abbreviation at the end or an earlier sentence keeps the stops
    assert f.apply_style("Done. See you at 5 p.m.", "casual") == "Done. See you at 5 p.m."
    assert f.apply_style("Hello. Wait...", "casual") == "Hello. Wait..."


def test_tidy_keeps_the_space_before_a_word_that_starts_with_a_dot():
    assert f.tidy("i use .NET at work") == "I use .NET at work"
    assert f.tidy("open the .env file , then close it .") == "Open the .env file, then close it."
    assert f.tidy("leave a .5 mm gap") == "Leave a .5 mm gap"
    assert f.tidy("Node, .NET and Go") == "Node, .NET and Go"
    assert f.tidy(".NET is good") == ".NET is good"
    assert f.tidy("files:\n.env\n.gitignore") == "Files:\n.env\n.gitignore"
    # stray punctuation is still cleaned up
    assert f.tidy("he left . then i left") == "He left. Then I left"
    assert f.tidy("wait ... what") == "Wait... what"
    assert f.tidy(", . so we go") == "So we go"
    assert f.tidy("...so we go") == "So we go"


@pytest.mark.parametrize("style, expected", [
    ("formal", "I use .NET at work."),
    ("casual", "I use .NET at work"),
    ("very_casual", "i use .NET at work"),
])
def test_dot_words_survive_every_style(style, expected):
    assert f.format_text("I use .NET at work.", settings(), style) == expected


def test_tidy_keeps_closing_quote_after_comma():
    for text in ('"Ship it," she said, "today."', "“Wait,” he said", "See 'this,' okay", "(Yes,) okay"):
        assert f.tidy(text) == text
    # an opening quote or a plain word after a comma still gets its space
    assert f.tidy('She said,"hello" to me') == 'She said, "hello" to me'
    assert f.tidy("hi,there") == "Hi, there"


def test_words_with_their_own_capitals_keep_their_case():
    assert f.tidy("iPhone is here. eBay too. hello") == "iPhone is here. eBay too. Hello"
    assert f.apply_newlines("Buy list new line iPhone new line milk") == "Buy list\niPhone\nMilk"
    assert f.apply_style("AI is great. USA won.\nOpenAI too. I agree. It's fine.", "very_casual") == \
        "AI is great USA won\nOpenAI too i agree it's fine"


@pytest.mark.parametrize("style", ["formal", "casual", "very_casual"])
def test_dictionary_word_at_the_start_keeps_its_case(style):
    s = settings(dictionary=["iPhone"])
    assert f.format_text("iphone is charging", s, style) == "iPhone is charging"


def test_smiley_keeps_its_space():
    for text in ("Thanks :)", "See you ;-)", "Great ;D", "Oh no :( see you", "Ok\n:)"):
        assert f.tidy(text) == text
    # ordinary colons and semicolons are still tidied
    assert f.tidy("Options : (a) and (b) ; done") == "Options: (a) and (b); done"
    assert f.tidy("First;Do it") == "First; Do it"


@pytest.mark.parametrize("style, expected", [
    ("formal", "Thanks a lot :)"),
    ("casual", "Thanks a lot :)"),
    ("very_casual", "thanks a lot :)"),
])
def test_smiley_from_a_replacement(style, expected):
    s = settings(replacements={"smiley": ":)"})
    assert f.format_text("thanks a lot smiley", s, style) == expected


def test_etc_and_vs_do_not_end_a_sentence():
    assert f.tidy("bring pens, paper, etc. and send the list") == "Bring pens, paper, etc. and send the list"
    assert f.tidy("compare python vs. java . then pick one") == "Compare python vs. java. Then pick one"
    # a new sentence that Whisper already capitalised stays one
    assert f.tidy("Bring pens, etc. Then call me.") == "Bring pens, etc. Then call me."
    # only the whole word counts, not a word that ends the same way
    assert f.tidy("check the revs. then stop") == "Check the revs. Then stop"


def test_casual_styles_keep_the_dot_of_etc_and_vs():
    assert f.apply_style("Bring pens, etc.", "casual") == "Bring pens, etc."
    assert f.apply_style("Bring pens, etc. and call me.", "casual") == "Bring pens, etc. and call me"
    assert f.apply_style("Python vs. Java today.", "very_casual") == "python vs. Java today"
