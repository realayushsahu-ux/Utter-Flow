# Security

## Where Utter keeps your data

Everything Utter saves lives in one folder on your PC: `%APPDATA%\Utter`
(paste that into the Explorer address bar to open it).

| File | What it holds |
|---|---|
| `settings.json` | All settings, **including your Groq API key in plain text** |
| `history.db` | Your saved dictations (SQLite) |
| `utter.log`, `utter.log.old`, `crash.log` | Error and timing logs |
| `assets\` | The start/stop sounds |

The key is not encrypted. It is protected only by your Windows account, so anyone
(or any program) that can read files as you can read it. Don't share or upload
`settings.json`.

Nothing from this folder is ever sent anywhere, except:

- **Groq engine** (`api.groq.com`): your audio, plus the text for smart cleanup,
  Command Mode and Hinglish. Your key is sent only to Groq, over HTTPS.
  Pick **On this PC only** to keep audio offline.
- **Update check** (`api.github.com`): reads the latest release number. No personal data is sent.

## How to remove your API key

1. **Settings → Groq API key**: clear the box. Utter shows *Key removed* and saves at once.
2. Revoke the key at [console.groq.com/keys](https://console.groq.com/keys) too,
   especially if you think it leaked. A revoked key stops working everywhere.

## How to remove everything

1. Quit Utter (tray icon → Quit Utter).
2. To delete only dictations: **History → Clear all**.
3. To delete all data: delete the `%APPDATA%\Utter` folder.
   The installer's uninstaller keeps this folder on purpose, so delete it by hand.

## Reporting a security problem

Please report it through the repository's **Security** tab
(*Report a vulnerability*) so it stays private until fixed. If that is not
available, open an issue that describes the problem **without** including any
API key, log file or dictation text.
