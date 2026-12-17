<p align="center">
  <img src="docs/logo.png" width="112" alt="Utter logo">
</p>

<h1 align="center">Utter</h1>

<p align="center">
  <b>Speak in any app. Utter types it, cleaned up.</b><br>
  Free voice dictation for Windows, with Hinglish support.
</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="Qt" src="https://img.shields.io/badge/UI-PySide6-41CD52?logo=qt&logoColor=white">
  <img alt="Whisper" src="https://img.shields.io/badge/Speech-Whisper-111111">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-yellow">
</p>

<p align="center">
  <img src="docs/shot_home.png" width="760" alt="Utter home screen">
</p>

---

## What it does

Hold **Ctrl + Win**, talk, let go. Your words appear wherever your cursor is: WhatsApp, Gmail, ChatGPT, VS Code, Word, anywhere. Fillers are removed and punctuation is added for you.

<p align="center">
  <img src="docs/pill_recording.png" width="300" alt="Recording pill"><br>
  <sub>A small pill at the bottom of the screen shows your voice while you speak. It never steals focus.</sub>
</p>

## Features

| | |
|---|---|
| ⚡ **Fast** | About 0.7 s from "stop talking" to text, using Groq's Whisper large-v3-turbo (free key) |
| 🔌 **Works offline too** | Falls back to faster-whisper on your PC when there's no key or no internet |
| 🇮🇳 **Hinglish mode** | Speak Hindi + English mixed and get Roman letters: *"kal main office thoda late aaunga"* |
| 🧹 **Auto cleanup** | Removes "um / uh / hmm" and repeated words, fixes capitals and punctuation |
| 🧠 **Smart AI cleanup** | "meet at 5, no wait, 6" → "meet at 6". Turns spoken lists into proper lists |
| ✍️ **Command Mode** | Select text, hold **Ctrl + Win + Alt** and say "make it shorter" or "translate to English" |
| 🎨 **Style per app** | Formal for email, casual for WhatsApp, chosen automatically from the app you're in |
| 📖 **Dictionary** | Names and jargon spelt right every time, plus "when I say X, write Y" replacements |
| ⚡ **Snippets** | Say "my email" → your full address. Great for links, addresses and sign-offs |
| 🗣️ **Voice commands** | "new line", "new paragraph", "bullet point", "scratch that", plus optional spoken punctuation ("comma", "full stop") |
| 🙌 **Hands-free** | Tap **Space** while holding the shortcut and keep talking without holding keys |
| 📊 **History & stats** | Searchable history, words dictated, speaking speed, streak, time saved |
| 🔁 **Paste again** | **Alt + Shift + Z** types your last dictation again |
| 📤 **Export & backup** | History to CSV or Markdown; dictionary, replacements and snippets to JSON |
| 🌙 **Dark mode** | The main window follows Windows' light or dark app theme |
| 🧪 **Try it in Settings** | A test box to check your mic and settings without switching apps |
| 🔒 **Private** | Your key and history stay on your PC. Nothing is stored in the cloud |

## Screenshots

<table>
  <tr>
    <td><img src="docs/shot_style.png" alt="Style per app"></td>
    <td><img src="docs/shot_settings.png" alt="Settings"></td>
  </tr>
  <tr>
    <td align="center"><sub>Style per app</sub></td>
    <td align="center"><sub>Settings</sub></td>
  </tr>
  <tr>
    <td><img src="docs/shot_dictionary.png" alt="Dictionary"></td>
    <td><img src="docs/shot_snippets.png" alt="Snippets"></td>
  </tr>
  <tr>
    <td align="center"><sub>Dictionary</sub></td>
    <td align="center"><sub>Snippets</sub></td>
  </tr>
</table>

## Quick start

**Needs:** Windows 10/11, [Python 3.10+](https://www.python.org/downloads/) and a microphone.

1. Download this repo (**Code → Download ZIP**) and unzip it, or:
   ```powershell
   git clone https://github.com/realayushsahu-ux/Utter-Flow.git
   ```
2. Double-click **`Start Utter.bat`**. The first run installs the packages it needs.
3. *(Recommended)* Get a free Groq key for instant speed:
   - Go to [console.groq.com/keys](https://console.groq.com/keys) and sign in
   - **Create API Key** and copy it (it starts with `gsk_`)
   - In Utter: **Settings → Groq API key**, paste it and press **Test key**
4. Utter understands **Hindi and English**, mixed or separate. Never speak Hindi? Set **Settings → Language → English only**.

Want a stand-alone `.exe`? Double-click **`Build Utter.exe.bat`**.
It installs PyInstaller, builds into `dist\Utter\` (about 400 MB, takes a few minutes) and prints
`Done: dist\Utter\Utter.exe`. Copy the whole `dist\Utter` folder, not just the `.exe`.
Settings and history stay in `%APPDATA%\Utter`, so the `.exe` and the script version share them.
For a proper installer, open **`installer.iss`** in [Inno Setup](https://jrsoftware.org/isinfo.php) after the build and press **Compile**.

## Shortcuts

| Do this | What happens |
|---|---|
| Hold **Ctrl + Win**, speak, release | Text is typed where your cursor is |
| Hold **Ctrl + Win**, tap **Space** | Hands-free. Press **Ctrl + Win** again to finish |
| **Esc** while recording | Cancel |
| **Alt + Shift + Z** | Paste the last dictation again |
| Select text, hold **Ctrl + Win + Alt**, speak | Command Mode edits the selected text |
| **Ctrl + Win + Alt** with nothing selected | Writes what you ask for ("write a polite leave email") |

Every shortcut can be changed in Settings.

## How it works

```
 Hold shortcut ──► Microphone (16 kHz) ──► Whisper (Groq or local)
                                              │
               Paste into your app ◄── Cleanup (fillers, voice commands,
                                        dictionary, style, optional AI)
```

| File | Job |
|---|---|
| `utter/hotkey.py` | Global push-to-talk, hands-free and Command Mode keys |
| `utter/audio.py` | Microphone recording and the start/stop sounds |
| `utter/transcriber.py` | Speech-to-text: Groq cloud with a local faster-whisper fallback |
| `utter/formatter.py` | Fillers, "scratch that", new lines, dictionary, snippets, styles |
| `utter/ai.py` | Smart cleanup, Command Mode, Hinglish in Roman letters |
| `utter/system.py` | Active-app detection, pasting, launch at startup |
| `utter/ui/` | Pill overlay, home window, logo, theme |

## Privacy

- Your Groq key, settings and dictation history are saved only in `%APPDATA%\Utter` on your PC.
- Audio goes to Groq only when you use the Groq engine. Pick **On this PC only** to keep everything offline.
- After pasting, Utter puts back whatever you had copied before.
- How the key is stored and how to remove it: [SECURITY.md](SECURITY.md).

## Roadmap

Upcoming improvements are listed in [ROADMAP.md](ROADMAP.md); past changes are in [CHANGELOG.md](CHANGELOG.md).
Want to help? See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, tests and code style.

## License

[MIT](LICENSE). Free to use, change and share.
