# Utter — voice dictation for every app

![Utter logo](docs/logo.png)

Hold a key, talk, let go. Your words show up — cleaned up — in whatever app you're typing in.

## How to use

| Do this | What happens |
|---|---|
| Hold **Ctrl + Win**, speak, release | Text is typed where your cursor is |
| Hold **Ctrl + Win**, tap **Space** | Hands-free: keep talking, press **Ctrl + Win** again to finish |
| **Esc** while recording | Cancel |
| Select text, hold **Ctrl + Win + Alt**, say "make this shorter" | Command Mode rewrites the selected text |
| Nothing selected + Command Mode, say "write a polite leave email" | Writes it for you |
| Say "new line", "new paragraph", "scratch that" | Voice commands |

## Features

- Floating pill at the bottom of the screen with a live waveform (never steals focus)
- Works in every app: pastes through the clipboard, then puts your old clipboard back
- Removes "um / uh / hmm" and repeated words, fixes punctuation and capitals
- **Style per app**: Formal / Casual / very casual for personal chats, work chats, email and everything else
- **Dictionary**: names and jargon spelt right; **Replacements**: "cloud code" → "Claude Code"
- **Snippets**: say "my email" → your full email address
- **Smart cleanup (AI)**: "meet at 5, no wait, 6" → "meet at 6"
- History with search, copy and delete; stats (words, WPM, streak, time saved)
- 99 languages, including Hindi and Hinglish
- Tray icon, pause, launch at startup, shortcut recorder, mic picker and level test

## Speech engines

- **Groq cloud (default)** — Whisper large-v3-turbo, about half a second. Free key from console.groq.com → API Keys, paste it in Settings. The same key powers AI cleanup and Command Mode.
- **On this PC** — faster-whisper, offline and private. Used automatically if there's no key or no internet. Slower on older PCs.
- **Ollama** (optional) — local AI for cleanup/commands: install Ollama, run `ollama pull qwen2.5:3b`, pick Ollama in Settings.

## Run

Double-click **Start Utter.bat**. To make a stand-alone `.exe`, double-click **Build Utter.exe.bat**.

Your settings and history are kept in `%APPDATA%\Utter`.
