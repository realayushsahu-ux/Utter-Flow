# Contributing to Utter

Thanks for helping! Utter is a small Windows app, so changes should stay small and focused too.

## Setup

Needs Windows 10/11 and Python 3.10+ (CI uses 3.12).

```powershell
git clone https://github.com/realayushsahu-ux/Utter-Flow.git
cd Utter-Flow
python -m pip install -r requirements.txt pytest pyflakes
python run_utter.py
```

Turn on the privacy check before your first commit. It blocks commits that contain
API keys, personal email addresses or private files (`settings.json`, `history.db`, audio):

```powershell
copy tools\pre-commit .git\hooks\pre-commit
```

Never skip it with `--no-verify`. If it stops a commit, remove the private data instead.

## Tests

Run both before you open a pull request. CI ([`.github/workflows/tests.yml`](.github/workflows/tests.yml))
runs the same two commands on `windows-latest`:

```powershell
python -m pyflakes utter tools tests
python -m pytest -q
```

- `tests/conftest.py` points `APPDATA` at a throwaway folder, so tests never read or change
  your real settings, API key or history. Keep it that way.
- Mock all network calls (Groq, GitHub). Tests must pass offline.
- Never start the global keyboard hook or send real keystrokes from a test.
- For UI changes, build the widget with `QT_QPA_PLATFORM=offscreen` and add a test that constructs it.
- Add or update a test for every behaviour you change.

## Code style

- Follow the code around your change: 4-space indents, short module and function docstrings,
  type hints where they help, plain-English names.
- Keep each module to its job (see the file table in [README.md](README.md#how-it-works)):
  `app.py` wires things together, the UI lives in `utter/ui/`.
- `pyflakes` must be clean. There is no auto-formatter, so don't reformat lines you didn't change.
- User-facing text should be short and friendly, and say what to do next.
- Don't remove existing features (for example Hinglish mode or the pill watchdog that
  rebuilds the overlay after sleep) without discussing it in an issue first.

## Privacy

This repo is public. Use only made-up demo text in tests, docs and screenshots
(`tools/screenshots.py` renders the README images from a throwaway demo profile).
Never commit anything from `%APPDATA%\Utter`, API keys, or personal names, emails or paths.
See [SECURITY.md](SECURITY.md) for where Utter keeps user data.

## Pull requests

- One change per pull request, with a short description of what and why.
- Add a line to [CHANGELOG.md](CHANGELOG.md) for anything users will notice.
- Planned work is in [ROADMAP.md](ROADMAP.md).
