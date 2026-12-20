"""Speaking speed counts only words that were really spoken."""
from utter import store


def test_command_mode_text_does_not_inflate_wpm(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_FILE", tmp_path / "history.db")
    h = store.History()
    h.add("Demo", "dictate", "", "word " * 20, 10)          # 120 words per minute
    h.add("Demo", "command", "write a mail", "word " * 300, 3)
    st = h.stats()
    h.db.close()
    assert st["wpm"] == 120
    assert st["words"] == 320
