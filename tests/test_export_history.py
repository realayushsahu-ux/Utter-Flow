"""History export: all dictations can be saved as CSV or Markdown."""
import csv
import io
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from utter.store import History, export_history, history_to_csv, history_to_markdown

ROWS = [
    (1.7e9, "Notepad", "dictate", "Let's ship it on Friday.", "uh lets ship it on friday", 5, 2.04),
    (1.7e9 + 60, "Gmail", "command", "Kal milte hain, namaste 🙏", "kal milte hain namaste", 4, 1.5),
]


def test_csv_has_header_and_all_fields():
    rows = list(csv.reader(io.StringIO(history_to_csv(ROWS))))
    assert rows[0] == ["date", "time", "app", "mode", "text", "original", "words", "seconds"]
    assert rows[1][2:] == ["Notepad", "dictate", "Let's ship it on Friday.", "uh lets ship it on friday", "5", "2.0"]
    assert len(rows) == 3


def test_markdown_groups_by_day():
    md = history_to_markdown(ROWS)
    assert md.startswith("# Utter history")
    assert md.count("\n## ") == 1
    assert "Notepad: Let's ship it on Friday." in md and "Gmail: Kal milte hain" in md
    assert "No dictations yet" in history_to_markdown([])


def test_export_history_picks_format_from_extension(tmp_path):
    export_history(ROWS, str(tmp_path / "h.md"))
    export_history(ROWS, str(tmp_path / "h.csv"))
    assert (tmp_path / "h.md").read_text(encoding="utf-8").startswith("# Utter history")
    raw = (tmp_path / "h.csv").read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and "🙏".encode() in raw


def test_export_rows_oldest_first():
    h = History()
    h.clear()
    h.add("Notepad", "dictate", "first one", "First one.", 1.0)
    h.add("Notepad", "dictate", "second one", "Second one.", 1.0)
    rows = h.export_rows()
    assert [r[3] for r in rows] == ["First one.", "Second one."]
    h.clear()


def test_home_page_has_export_button():
    from types import SimpleNamespace
    from PySide6.QtWidgets import QApplication, QPushButton
    from utter.ui.main_window import HomePage

    QApplication.instance() or QApplication([])
    h = History()
    h.clear()
    page = HomePage(SimpleNamespace(history=h))
    assert any(b.text() == "Export" for b in page.findChildren(QPushButton))
