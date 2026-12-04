"""Re-render README screenshots with DEMO data only (never your real history or settings)."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="utter-demo-")   # isolated, throwaway profile

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
from utter import audio  # noqa: E402
from utter.store import History  # noqa: E402
from utter.ui.main_window import MainWindow  # noqa: E402
from utter.ui.theme import QSS  # noqa: E402

app.setStyleSheet(QSS)


class Demo:
    history = History()
    recorder = audio.Recorder()
    hotkeys = None

    def on_level(self, v):
        pass

    def tray_hint(self):
        pass


d = Demo()
d.history.add("WhatsApp", "dictate", "", "Hey are you free for lunch tomorrow? Let's do 12 if that works for you", 4.2)
d.history.add("Gmail", "dictate", "", "Hi team, quick update: the build is green and we ship on Friday. Thanks!", 7.5)
w = MainWindow(d)
w.show()
for i, name in enumerate(["home", "dictionary", "snippets", "style", "settings"]):
    w.go(i)
    for _ in range(5):
        app.processEvents()
    w.grab().save(str(ROOT / "docs" / f"shot_{name}.png"))
print("screenshots saved to docs/")
