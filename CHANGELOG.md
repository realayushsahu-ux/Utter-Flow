# Changelog

All notable changes to Utter are listed here, newest first.
Numbers like (#12) point to the item in [ROADMAP.md](ROADMAP.md).

## [1.0.0] - unreleased

### 2026-12-12
- README feature list and shortcuts brought up to date (#49).

### 2026-12-11
- Settings: a "Test dictation" box to try Utter without switching apps (#48).
- CONTRIBUTING.md with setup, test and code-style notes (#47).
- Tooltips for every setting (#46).
- Friendly message with a link to Windows microphone privacy settings when the mic is blocked (#45).
- "Reset to defaults" button in Settings; history is kept unless you ask (#44).
- Fresh README screenshots made from demo data (#43).
- SECURITY.md: where the API key is stored and how to remove it (#42).
- `Build Utter.exe.bat` no longer drags in torch and other unused libraries, and says clearly when a build fails (#41).

### 2026-12-10
- GitHub Actions runs pyflakes and pytest on Windows (#38).
- Inno Setup script (`installer.iss`) for a per-user Windows installer (#40).
- Settings shows an "Update available" note when GitHub has a newer release (#39).
- Version number and an About card in Settings (#36).
- Startup time is written to the log (#35).
- The local model is freed after 15 minutes of Groq-only use (#34).

### 2026-12-09
- faster-whisper is imported only when the local model is needed, so startup is faster with Groq (#33).
- AI cleanup is skipped when the text is already clean (#32).
- 300 ms pre-roll so the first word is not cut off, with an optional Instant start (#31).
- One reused HTTP session for all Groq calls (#30).
- Time per stage (record, upload, cleanup, paste) is logged and averaged in Settings (#29).
- Dictionary word suggestions from history (#28).

### 2026-12-08
- Setting for the maximum recording length (#27).
- Crashes and unexpected exits are logged; a guardian restarts Utter if it closes by itself.
- Fixed: the pill disappearing after the PC sleeps.
- Quiet-voice boost before transcription (#26).
- Command Mode presets list in Settings (#25).
- Snippet variables `{date}`, `{time}`, `{day}` (#24).
- Import / export of dictionary, replacements and snippets as JSON (#23).
- Export history to CSV and Markdown (#22).
- Dismissible "How to use" cards on Home (#21).

### 2026-12-07
- Dark main window when Windows apps use dark mode (#20).
- Setting to put the pill at the bottom or top centre (#19).
- Elapsed-time counter on the hands-free pill (#18).
- 7-day words bar chart on Home (#17).
- History "Show original" reveals the raw transcript (#16).
- Hotkey to paste the last dictation again, Alt+Shift+Z (#15).
- Hinglish spelling tidy-up behind a Settings toggle (#14).

### 2026-12-06
- Style page lets you add your own apps to each category (#13).
- A trailing hallucinated "Thank you." is dropped on long clips (#12).
- History "Add word" button adds a picked word to the dictionary (#11).
- A space is added when dictating again in the same app (#10).
- Voice command "bullet point" (#9).
- Optional spoken punctuation (#8).

### 2026-12-05
- Tray menu item "Open log folder" (#7).
- Falls back to the local model when Groq is rate limited (#6).
- Clear pill message when the Groq key is rejected (#5).
- Groq is retried once before falling back to the local model (#4).
- `utter.log` is rotated when it passes 1 MB (#3).
- Unit tests for the formatter, hotkey parsing and silence trimming (#1, #2).

### 2026-12-04
- First version: voice dictation for Windows with a floating pill, Groq or local Whisper transcription and AI cleanup.
- README with screenshots, setup guide and MIT license.
- The dictation pill stays always visible.
