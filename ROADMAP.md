# Utter roadmap

Each item is one small, real, tested change. Days 1 to 7 (items 1 to 49) are done: reliability, dictation quality, everyday UX, features, speed, packaging and docs.
New requests go in **Your requests** at the bottom and are picked up in order.
`[ ]` to do · `[x]` done · `[~]` skipped (reason written next to it)

## Day 1: Reliability
- [x] 1. Add pytest unit tests for `utter/formatter.py` (fillers, scratch that, new line, replacements, snippets, styles, URLs/emails stay intact)
- [x] 2. Add tests for `hotkey.parse_combo`/`norm` and `transcriber.trim_silence`
- [x] 3. Rotate `utter.log` when it passes 1 MB (keep one `.old` copy)
- [x] 4. Groq: retry once on timeout / 5xx before falling back to the local model
- [x] 5. Clear pill message when the Groq key is rejected (401): "Groq key is wrong - check Settings"
- [x] 6. Groq rate limit (429): fall back to local model and show "Groq busy - using offline model"
- [x] 7. Tray menu item "Open log folder"

## Day 2: Dictation quality
- [x] 8. Optional spoken punctuation ("comma", "full stop", "question mark", "exclamation mark") with a Settings toggle, off by default
- [x] 9. Voice command "bullet point" starts a "- " list line
- [x] 10. Add a space before the text when dictating again in the same app within 60 seconds, so sentences don't stick together
- [x] 11. History: "Add to dictionary" button per item (pick a word, add a replacement)
- [x] 12. Drop a trailing hallucinated "Thank you." / "Thanks for watching." at the end of long clips
- [x] 13. Style page: let the user add their own app names (process names) to each category
- [x] 14. Hinglish spelling tidy-up map (e.g. "nahin"→"nahi", "haan ji" kept) behind a toggle, with tests

## Day 3: Everyday UX
- [x] 15. Hotkey to paste the last dictation again (default Alt+Shift+Z, changeable)
- [x] 16. History: show the raw transcript on hover/expand next to the cleaned text
- [x] 17. Home: a 7-day words bar chart under the stats
- [x] 18. Pill: show an elapsed-time counter in hands-free mode
- [x] 19. Setting for pill position (bottom centre / top centre)
- [x] 20. Dark theme for the main window, following Windows' app theme
- [x] 21. Home: "How to use" cards for new users (hold, hands-free, command mode), dismissible

## Day 4: Features
- [x] 22. Export history to CSV and Markdown
- [x] 23. Import / export dictionary, replacements and snippets as JSON
- [x] 24. Snippet variables: {date}, {time}, {day}
- [x] 25. Command Mode quick presets list in Settings ("make shorter", "fix grammar", "translate to English"…)
- [x] 26. Quiet-voice boost: normalise very quiet recordings before transcription
- [x] 27. Setting for maximum recording length (default 6 min)
- [x] 28. Suggest dictionary words: names the user often dictates that Whisper spells inconsistently

## Day 5: Speed
- [x] 29. Log time per stage (record, upload, AI cleanup, paste) and show the average in Settings
- [x] 30. Reuse one HTTP connection (requests.Session) for all Groq calls
- [x] 31. 300 ms pre-roll buffer so the first word is never cut off
- [x] 32. Skip AI cleanup when the text is already clean (short, no fillers/corrections)
- [x] 33. Lazy-import faster-whisper so the app starts faster when Groq is used
- [x] 34. Free the local model's memory after 15 minutes of Groq-only use
- [x] 35. Measure startup time and log it

## Day 6: Packaging
- [x] 36. Version number + About section in Settings
- [x] 37. CHANGELOG.md (backfilled from git history)
- [x] 38. GitHub Actions workflow running pyflakes + pytest on windows-latest
- [x] 39. Check GitHub releases for a newer version and show a small "Update available" note
- [x] 40. Inno Setup script (`installer.iss`) for a proper Windows installer
- [x] 41. Fix/verify `Build Utter.exe.bat` (PyInstaller) and document it
- [x] 42. SECURITY.md: where the API key is stored and how to remove it

## Day 7: Polish & docs
- [x] 43. Refresh README screenshots (script in `tools/screenshots.py`, demo data only)
- [x] 44. "Reset to defaults" button in Settings (keeps history unless asked)
- [x] 45. Friendly microphone-blocked message linking to Windows microphone privacy settings
- [x] 46. Tooltips for every setting
- [x] 47. CONTRIBUTING.md (setup, tests, code style)
- [x] 48. Settings: "Test dictation" box to try Utter without switching apps
- [x] 49. Final pass: run all tests, update README feature list and roadmap summary

## Your requests
New changes you ask for are added here (numbered after the last item) and done in order.
When nothing is left, each run finds one small real improvement (a bug, a missing test, an out-of-date doc), adds it here and does it.
- [x] 50. Fix crash when a replacement or dictionary word contains a backslash (e.g. a folder path)
- [x] 51. "Very casual" style: lowercase every new line too, and don't crash on text that is only "!"
- [x] 52. Keep "i.e." and "e.g." lowercase instead of turning them into "I.e." and capitalising the next word
- [x] 53. "Very casual" style: lowercase every sentence after a full stop or "!", and keep the dots of "i.e." / "e.g."
- [x] 54. Don't capitalise the word after a pause "..." (Whisper writes it mid-sentence)
- [x] 55. History search: treat "%" and "_" literally (searching "50%" no longer matches "500")
- [x] 56. Settings: a damaged settings.json value of the wrong type (e.g. "styles": null) falls back to the default instead of crashing
- [x] 57. Dictionary import: skip words that differ only in case ("openai" when "OpenAI" is already there), so two spellings don't fight
- [x] 58. History CSV export: keep text starting with "-", "=", "+" or "@" (e.g. bullet lists) as text, so Excel doesn't show #NAME?
- [x] 59. Keep the word after "a.m." / "p.m." lowercase ("5 p.m. tomorrow"), and keep their dots in "very casual" style
- [x] 60. Keep the full stop when a filler ("um.", "uh.") ends a sentence, so two sentences don't run together
- [x] 61. Keep repeated numbers ("PIN 1 1 2 2", "9 9 9") when collapsing stuttered words like "the the"
- [x] 62. Short tidy dictation with repeated numbers ("My PIN is 1 1 2 2.") skips the AI cleanup, so the AI can't collapse the digits
- [x] 63. Casual styles: drop the full stop after a number ("see you at 5") and the final stop of a message with a decimal ("3.5 lakh")
- [x] 64. Update check: only link to this repo's own release pages, not a lookalike repo whose name merely starts the same
- [x] 65. Inline snippets: expand every trigger in one pass, so a snippet's own text ("demo@example.com") is never changed by another trigger ("example")
- [x] 66. Dictionary suggestions: treat "Priyanka's" as the name "Priyanka", so a possessive is never suggested as its own spelling
- [x] 67. Replacements: apply every rule in one pass, so one rule's output ("color") is never changed again by another rule ("color" -> "colour")
- [x] 68. Fillers: keep "mm" after a number ("a 10 mm bolt"), since it means millimetres, not a pause
- [x] 69. AI cleanup: keep quotes that belong to the text ('"Ship it," she said, "today."'), only drop the ones the AI wraps its answer in
- [x] 70. AI cleanup: keep a "<" or ">" at the start or end of the text ("<3 miss you"), only drop the <<< >>> markers the AI echoes back
- [x] 71. Dictionary: apply every word in one pass, longest first, so "JS" never turns "Next.js" into "Next.JS"
- [x] 72. Settings: a local model name the list does not know (e.g. "large-v3" in an old settings.json) shows the default instead of crashing the Settings page
- [x] 73. Fillers: keep words repeated on purpose ("bye bye", "ha ha", Hinglish "dheere dheere", "kabhi kabhi") instead of collapsing them like a stutter
- [x] 74. Skip the AI cleanup for short tidy text with a word repeated on purpose ("Okay bye bye, see you tomorrow."), as it is not a stutter
- [x] 75. Fillers: remove "uh-huh" whole, instead of dropping only "uh" and leaving "-huh" in the text
- [x] 76. Settings: a number typed into settings.json's dictionary, replacements or snippets ("my pin": 1234) is read as text instead of crashing dictation
- [x] 77. Dictionary import: skip null, true/false and list entries in a backup file instead of adding them as the text "None" / "True" (numbers are still read as text)
- [x] 78. Settings: a hand-typed app name in settings.json's custom_apps ("work": "Figma.exe") is read as a one-item list of process names, so "fig" is not matched inside "figma" and "Add app" cannot crash
- [x] 79. Settings: a hand-typed Command Mode preset in settings.json ("rate it": 5) is read as text and a null one is dropped, instead of crashing the Settings page
- [x] 80. Settings: a hand-typed style in settings.json ("work": "Casual", "very casual") is read as that style instead of silently falling back to formal; an unknown one is dropped
- [x] 81. Settings: a hand-typed language in settings.json ("EN", " Hinglish ", or blank) is read as "en" / "hinglish" / auto-detect, instead of being sent to Whisper as-is and failing
- [x] 82. Settings: a hand-typed engine, AI provider or pill position in settings.json ("Groq", "Top") is read as that choice instead of silently using the other one; an unknown word falls back to the default
- [x] 83. Treat Whisper echoing back its whole style hint plus the dictionary words ("... theek hai? Utter, Kubernetes.") on a silent clip as "nothing heard" instead of typing it
- [x] 84. Settings: a hand-typed Groq key or model name in settings.json with a space or newline (" gsk_...\n") is trimmed, so the key is not sent as a broken header; a blank key counts as no key and a blank model name uses the default
- [x] 85. Tidy-up: keep the space before a word that starts with a dot ("I use .NET", "the .env file", "a .5 mm gap") instead of gluing it to the word before ("use.NET") or dropping the dot at the start of the text
- [x] 86. Tidy-up: keep a closing quote or bracket right after a comma ('"Ship it," she said') instead of adding a space before it ('"Ship it, " she said')
- [x] 87. Tidy-up: keep the case of words with their own capitals at the start of a sentence ("iPhone", "eBay", and "AI" / "OpenAI" in the very casual style) instead of writing "IPhone" or "aI"
- [x] 88. Tidy-up: keep the space before a smiley ("thanks :)", "see you ;-)", "great :D"), e.g. from a "smiley" -> ":)" replacement, instead of gluing it to the word before ("thanks:)")
- [x] 89. Settings: a settings.json saved by Notepad or PowerShell as "UTF-8 with BOM" is read normally, instead of silently resetting every setting (key, dictionary, styles) to the defaults
- [x] 90. Tidy-up: treat "etc." and "vs." as abbreviations, not sentence ends ("pens, paper, etc. and send it"), instead of capitalising the next word ("etc. And send it"); the casual styles keep their dot, like "p.m."
- [x] 91. Fillers: remove "mm-hmm" whole, and keep "uh-oh", "ah-ha", "nuh-uh" and "a 10-mm bolt" as they are, instead of leaving half of the word behind ("-oh, the build broke", "a 10- bolt")
- [x] 92. Voice commands: "delete that" inside a sentence ("Can you delete that file?", "Please don't delete that.") is kept as text instead of wiping the words before it; on its own ("Meet at 5. Delete that. Meet at 6.") it still removes the last sentence
- [x] 93. Voice commands: "new line", "next line", "new paragraph" and "bullet point" after a word like "a" or "the" ("We launched a new line of shoes.", "Add a bullet point about pricing.") are kept as text instead of breaking the line and losing the words
- [x] 94. Spoken punctuation: "comma", "full stop", "question mark" and "exclamation mark" after a word like "a" or "the" ("Add a comma after the name.", "The car came to a full stop."), and "comma-separated", are kept as text instead of turning into a mark and losing the words
- [x] 95. Hindi mode: a made-up "धन्यवाद।" on a silent recording is dropped, like "Thank you." already was
- [x] 96. Voice commands: "nayi line" and "naya paragraph" work like "new line" and "new paragraph"; "ek nayi line likho" stays text
- [x] 97. Home: speaking speed (WPM) counts only dictated words, not the long texts Command Mode writes
- [x] 98. AI cleanup and Command Mode: when one Groq model hits its limit (429), the next model is tried instead of giving up
- [x] 99. AI: when every Groq model fails, the model list is fetched again next time instead of staying out of date until a restart
- [x] 100. AI cleanup: an answer in Hindi script is ignored when the text was in Roman letters, so Hinglish stays Hinglish
