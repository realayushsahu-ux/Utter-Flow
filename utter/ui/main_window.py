"""The Utter home window: Home (stats + history), Dictionary, Snippets, Style, Settings."""
from __future__ import annotations

import datetime as dt

from PySide6.QtCore import QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication, QPainter
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
                               QProgressBar, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
                               QCheckBox, QDialog, QDialogButtonBox)

from .. import REPO_URL, __version__, system
from ..config import (CATEGORIES, CATEGORY_LABELS, COMMAND_PRESETS, RECORD_LIMIT_CHOICES, app_key, export_vocab,
                      import_vocab, reset_to_defaults, settings)
from ..store import export_history, suggest_dictionary_words
from ..timing import StageTimes
from .logo import app_icon, logo_pixmap
from .theme import c as theme_color, is_dark

LANGUAGES = [("auto", "Auto-detect"), ("hinglish", "Hinglish - Hindi + English mix"), ("en", "English"), ("hi", "Hindi"), ("es", "Spanish"),
             ("fr", "French"), ("de", "German"), ("pt", "Portuguese"), ("ar", "Arabic"), ("bn", "Bengali"),
             ("mr", "Marathi"), ("ta", "Tamil"), ("te", "Telugu"), ("ur", "Urdu"), ("ja", "Japanese"),
             ("zh", "Chinese"), ("ru", "Russian"), ("it", "Italian"), ("ko", "Korean")]
LOCAL_MODELS = [("tiny", "Tiny - fastest, rough"), ("base", "Base - fast"),
                ("small", "Small - balanced (recommended for CPU)"), ("medium", "Medium - accurate, slower"),
                ("large-v3-turbo", "Large v3 Turbo - best, needs a strong PC/GPU")]
STYLE_OPTS = [("formal", "Formal", "Caps + Punctuation", "Hey, are you free for lunch tomorrow? Let's do 12 if that works for you."),
              ("casual", "Casual", "Caps + Less punctuation", "Hey are you free for lunch tomorrow? Let's do 12 if that works for you"),
              ("very_casual", "very casual", "No Caps + Less punctuation", "hey are you free for lunch tomorrow? let's do 12 if that works for you")]


def pretty_combo(combo: str) -> str:
    names = {"ctrl": "Ctrl", "windows": "Win", "alt": "Alt", "shift": "Shift", "space": "Space"}
    return " + ".join(names.get(k, k.title()) for k in combo.split("+"))


# ---------------------------------------------------------------- small widgets
class Toggle(QAbstractButton):
    def __init__(self, checked: bool = False) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(40, 22)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        on = QColor("#8B5CF6") if is_dark() else QColor("#15131C")
        p.setBrush(on if self.isChecked() else QColor(theme_color("#D9D5CC")))
        p.drawRoundedRect(QRectF(0, 0, 40, 22), 11, 11)
        p.setBrush(QColor("white"))
        x = 20 if self.isChecked() else 2
        p.drawEllipse(QRectF(x, 2, 18, 18))
        p.end()


class WordsChart(QWidget):
    """A small bar chart of words per day (oldest left, today right) with day names underneath."""

    def __init__(self) -> None:
        super().__init__()
        self.data: list[tuple[dt.date, int]] = []
        self.setMinimumHeight(120)

    def set_data(self, data: list[tuple[dt.date, int]]) -> None:
        self.data = list(data)
        best = max((w for _d, w in self.data), default=0)
        self.setToolTip("\n".join(f"{d.strftime('%a %d %b')}: {w:,} words" for d, w in self.data))
        self.setAccessibleName(f"Words per day, last {len(self.data)} days, best {best:,}")
        self.update()

    def paintEvent(self, _e) -> None:
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        n = len(self.data)
        top, label_h = 16, 18
        bar_area = self.height() - top - label_h
        slot = self.width() / n
        bar_w = min(34.0, slot * 0.55)
        best = max(w for _d, w in self.data) or 1
        today = dt.date.today()
        for i, (d, words) in enumerate(self.data):
            x = i * slot + (slot - bar_w) / 2
            h = max(3.0, bar_area * words / best) if words else 3.0
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#8B5CF6") if d == today else QColor(theme_color("#15131C")) if words else QColor(theme_color("#E7E4DC")))
            p.drawRoundedRect(QRectF(x, top + bar_area - h, bar_w, h), 4, 4)
            p.setPen(QColor(theme_color("#8E8A97")))
            if words:
                p.drawText(QRectF(i * slot, top + bar_area - h - 16, slot, 14), Qt.AlignCenter,
                           f"{words / 1000:.1f}k" if words >= 1000 else str(words))
            p.drawText(QRectF(i * slot, self.height() - label_h, slot, label_h), Qt.AlignCenter,
                       "Today" if d == today else d.strftime("%a"))
        p.end()


def label(text: str, obj: str = "", wrap: bool = False) -> QLabel:
    l = QLabel(text)
    if obj:
        l.setObjectName(obj)
    l.setWordWrap(wrap)
    return l


def card() -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName("Card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(10)
    return f, lay


def row(title: str, sub: str, widget: QWidget, tip: str = "") -> QWidget:
    """A settings line: title and hint on the left, the control on the right. Hovering the line or
    the control shows `tip` (or the hint) as a tooltip, so every setting explains itself."""
    w = QWidget()
    tip = tip or sub
    if tip:
        w.setToolTip(tip)
        if not widget.toolTip():
            widget.setToolTip(tip)
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 4, 0, 4)
    v = QVBoxLayout()
    v.setSpacing(1)
    v.addWidget(label(title, "H3"))
    if sub:
        v.addWidget(label(sub, "Small", wrap=True))
    h.addLayout(v, 1)
    h.addWidget(widget, 0, Qt.AlignRight | Qt.AlignVCenter)
    return w


def kbd_row(combo: str, dark: bool = False) -> QWidget:
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(5)
    for k in pretty_combo(combo).split(" + "):
        h.addWidget(label(k, "Kbd" if dark else "KbdLight"))
    h.addStretch()
    return w


def scroll_page(inner: QWidget) -> QScrollArea:
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sa.setWidget(inner)
    inner.setObjectName("Content")
    return sa


def page_layout() -> tuple[QWidget, QVBoxLayout]:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(40, 34, 40, 34)
    lay.setSpacing(16)
    return w, lay


# ---------------------------------------------------------------- pages
class HomePage(QWidget):
    def __init__(self, app) -> None:
        super().__init__()
        self.app = app
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner, lay = page_layout()
        outer.addWidget(scroll_page(inner))

        self.greet = label("", "H1")
        lay.addWidget(self.greet)

        self.tips, tl = card()
        th = QHBoxLayout()
        th.addWidget(label("How to use Utter", "H3"))
        th.addStretch()
        got_it = QPushButton("Got it")
        got_it.setObjectName("Ghost")
        got_it.setToolTip("Hide these tips")
        got_it.clicked.connect(self._dismiss_tips)
        th.addWidget(got_it)
        tl.addLayout(th)
        tips_row = QHBoxLayout()
        tips_row.setSpacing(12)
        self.tip_keys = {}
        for key, title, text in (
                ("hold", "Hold to talk", "Hold the keys, speak, let go. Your words are typed where the cursor is."),
                ("handsfree", "Hands-free", "While holding, tap the extra key. Keep talking with your hands free, "
                                            "press the hotkey again to stop."),
                ("command", "Command mode", "Select some text, hold these keys and say what to do, "
                                            "like \"make it shorter\".")):
            box = QVBoxLayout()
            box.setSpacing(6)
            box.addWidget(label(title, "H3"))
            keys = QHBoxLayout()
            keys.setContentsMargins(0, 0, 0, 0)
            box.addLayout(keys)
            box.addWidget(label(text, "Small", wrap=True))
            box.addStretch()
            self.tip_keys[key] = keys
            tips_row.addLayout(box, 1)
        tl.addLayout(tips_row)
        self.tips.setVisible(not settings.s.tips_dismissed)
        lay.addWidget(self.tips)

        stats = QHBoxLayout()
        stats.setSpacing(12)
        self.stat_labels = {}
        for key, title in (("words", "Words dictated"), ("wpm", "Speaking speed (WPM)"),
                           ("streak", "Day streak"), ("saved", "Time saved")):
            f, l = card()
            num = label("0", "StatNum")
            l.addWidget(num)
            l.addWidget(label(title, "Small"))
            self.stat_labels[key] = num
            stats.addWidget(f)
        lay.addLayout(stats)

        chart_card, cl = card()
        ch = QHBoxLayout()
        ch.addWidget(label("Last 7 days", "H3"))
        ch.addStretch()
        self.week_total = label("", "Small")
        ch.addWidget(self.week_total)
        cl.addLayout(ch)
        self.chart = WordsChart()
        cl.addWidget(self.chart)
        lay.addWidget(chart_card)

        banner = QFrame()
        banner.setObjectName("Banner")
        b = QHBoxLayout(banner)
        b.setContentsMargins(20, 16, 20, 16)
        bv = QVBoxLayout()
        self.banner_title = label("", "")
        self.banner_title.setStyleSheet("font-size:15px;font-weight:700;color:white;")
        bv.addWidget(self.banner_title)
        bl = label("Talk naturally in any app - WhatsApp, Gmail, ChatGPT, VS Code. Release and your words appear, "
                   "cleaned up. Tap Space while holding for hands-free. Add Alt to edit selected text by voice.", wrap=True)
        bl.setStyleSheet("color:#BDB8CC;")
        bv.addWidget(bl)
        b.addLayout(bv, 1)
        pm = QLabel()
        pm.setPixmap(logo_pixmap(56, background=False))
        b.addWidget(pm)
        lay.addWidget(banner)

        hh = QHBoxLayout()
        hh.addWidget(label("History", "H2"))
        hh.addStretch()
        self.search = QLineEdit(placeholderText="Search your dictations")
        self.search.setFixedWidth(240)
        self.search.textChanged.connect(lambda: self.refresh())
        hh.addWidget(self.search)
        export = QPushButton("Export")
        export.setObjectName("Ghost")
        export.setToolTip("Save all your dictations as a CSV or Markdown file")
        export.clicked.connect(self._export)
        hh.addWidget(export)
        clear = QPushButton("Clear all")
        clear.setObjectName("Ghost")
        clear.clicked.connect(self._clear)
        hh.addWidget(clear)
        lay.addLayout(hh)

        self.list_box = QVBoxLayout()
        self.list_box.setSpacing(8)
        lay.addLayout(self.list_box)
        lay.addStretch()

    def _dismiss_tips(self) -> None:
        settings.s.tips_dismissed = True
        settings.save()
        self.tips.hide()

    def _set_tip_keys(self) -> None:
        s = settings.s
        combos = {"hold": s.hotkey, "handsfree": f"{s.hotkey}+{s.handsfree_key}", "command": s.command_hotkey}
        for key, keys in self.tip_keys.items():
            while keys.count():
                it = keys.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()
            keys.addWidget(kbd_row(combos[key]))

    def _export(self) -> None:
        name = f"utter-history-{dt.date.today():%Y-%m-%d}"
        path, _ = QFileDialog.getSaveFileName(self, "Export history", name + ".csv",
                                              "CSV spreadsheet (*.csv);;Markdown (*.md)")
        if not path:
            return
        try:
            export_history(self.app.history.export_rows(), path)
        except OSError as e:
            QMessageBox.warning(self, "Export history", f"Couldn't save the file:\n{e}")

    def _clear(self) -> None:
        if QMessageBox.question(self, "Clear history", "Delete all saved dictations? This can't be undone.") \
                == QMessageBox.Yes:
            self.app.history.clear()
            self.refresh()

    def refresh(self) -> None:
        h = dt.datetime.now().hour
        part = "morning" if h < 12 else "afternoon" if h < 17 else "evening"
        self.greet.setText(f"Good {part}")
        self.banner_title.setText(f"Hold  {pretty_combo(settings.s.hotkey)}  and start speaking")
        if not settings.s.tips_dismissed:
            self._set_tip_keys()
        st = self.app.history.stats()
        self.stat_labels["words"].setText(f"{st['words']:,}")
        self.stat_labels["wpm"].setText(str(st["wpm"]) if st["wpm"] else "-")
        self.stat_labels["streak"].setText(f"{st['streak']} {'day' if st['streak'] == 1 else 'days'}")
        m = st["saved_min"]
        self.stat_labels["saved"].setText(f"{m / 60:.1f} h" if m >= 60 else f"{m:.0f} min")
        days = self.app.history.daily_words(7)
        self.chart.set_data(days)
        self.week_total.setText(f"{sum(w for _d, w in days):,} words")

        while self.list_box.count():
            it = self.list_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        rows = self.app.history.recent(150, self.search.text().strip())
        if not rows:
            e = label("Your dictations will show up here.", "Muted")
            e.setAlignment(Qt.AlignCenter)
            e.setMinimumHeight(80)
            self.list_box.addWidget(e)
            return
        last_day = None
        for rid, ts, app_name, text, raw in rows:
            d = dt.date.fromtimestamp(ts)
            if d != last_day:
                last_day = d
                today = dt.date.today()
                name = "Today" if d == today else "Yesterday" if d == today - dt.timedelta(1) else d.strftime("%A, %d %b")
                self.list_box.addWidget(label(name.upper(), "Small"))
            self.list_box.addWidget(self._item(rid, ts, app_name, text, raw))

    def _item(self, rid, ts, app_name, text, raw="") -> QWidget:
        f = QFrame()
        f.setObjectName("Card")
        h = QHBoxLayout(f)
        h.setContentsMargins(16, 12, 10, 12)
        t = label(dt.datetime.fromtimestamp(ts).strftime("%I:%M %p").lstrip("0"), "Small")
        t.setFixedWidth(64)
        t.setAlignment(Qt.AlignTop)
        h.addWidget(t)
        v = QVBoxLayout()
        v.setSpacing(3)
        body = label(text, wrap=True)
        body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        v.addWidget(body)
        meta = QHBoxLayout()
        meta.addWidget(label(app_name, "Small"))
        v.addLayout(meta)
        if show_original(raw, text):
            orig = label(f"Original: {raw.strip()}", "Muted", wrap=True)
            orig.setTextInteractionFlags(Qt.TextSelectableByMouse)
            orig.hide()
            toggle = QPushButton("Show original")
            toggle.setObjectName("Ghost")
            toggle.setToolTip("What you said before the cleanup")
            toggle.clicked.connect(lambda: (orig.setHidden(not orig.isHidden()),
                                            toggle.setText("Show original" if orig.isHidden() else "Hide original")))
            meta.addWidget(toggle)
            v.addWidget(orig)
        meta.addStretch()
        h.addLayout(v, 1)
        copy = QPushButton("Copy")
        copy.setObjectName("Ghost")
        copy.clicked.connect(lambda: (QGuiApplication.clipboard().setText(text), copy.setText("Copied")))
        word = QPushButton("Add word")
        word.setObjectName("Ghost")
        word.setToolTip("Select a word in the text, then click to add it to your dictionary")
        word.clicked.connect(lambda: self._add_word(body.selectedText()))
        dele = QPushButton("Delete")
        dele.setObjectName("Ghost")
        dele.clicked.connect(lambda: (self.app.history.delete(rid), self.refresh()))
        bv = QVBoxLayout()
        bv.addWidget(copy)
        bv.addWidget(word)
        bv.addWidget(dele)
        bv.addStretch()
        h.addLayout(bv)
        return f

    def _add_word(self, selected: str) -> None:
        d = AddWordDialog(self, selected)
        if d.exec() and add_to_dictionary(d.heard.text(), d.write.text()):
            win = self.window()
            if hasattr(win, "dictionary"):
                win.dictionary.refresh()


def show_original(raw: str, final: str) -> bool:
    """History offers "Show original" only when the raw transcript differs from the cleaned text."""
    raw = (raw or "").strip()
    return bool(raw) and raw != (final or "").strip()


def add_to_dictionary(heard: str, write: str = "") -> str:
    """Save a word picked from history. With `write` it becomes a replacement (heard -> write),
    otherwise `heard` is added to the dictionary. Returns "word", "replacement" or "" if nothing was saved."""
    heard, write = heard.strip().strip(".,!?;:\"'"), write.strip()
    if not heard:
        return ""
    if write and write != heard:
        settings.s.replacements[heard] = write
        settings.save()
        return "replacement"
    if write:
        heard = write
    if heard not in settings.s.dictionary:
        settings.s.dictionary.append(heard)
        settings.save()
    return "word"


class AddWordDialog(QDialog):
    """Pick a word from a dictation: keep its spelling, or tell Utter what to write instead."""

    def __init__(self, parent, selected: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Add to dictionary")
        self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        v.addWidget(label("Word or phrase", "H3"))
        self.heard = QLineEdit(selected.strip(), placeholderText="e.g. cloud code")
        v.addWidget(self.heard)
        v.addWidget(label("Write instead (optional)", "H3"))
        self.write = QLineEdit(placeholderText="e.g. Claude Code - leave empty to just keep this spelling")
        v.addWidget(self.write)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)


class DictionaryPage(QWidget):
    def __init__(self, app) -> None:
        super().__init__()
        self.app = app
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner, lay = page_layout()
        outer.addWidget(scroll_page(inner))
        top = QHBoxLayout()
        tv = QVBoxLayout()
        tv.addWidget(label("Dictionary", "H1"))
        tv.addWidget(label("Teach Utter names, brands and jargon so it spells them right every time.", "Muted"))
        top.addLayout(tv, 1)
        for text, tip, fn in (("Import", "Add words, replacements and snippets from a JSON file", self._import),
                              ("Export", "Save your words, replacements and snippets as a JSON file", self._export)):
            btn = QPushButton(text)
            btn.setObjectName("Ghost")
            btn.setToolTip(tip)
            btn.clicked.connect(fn)
            top.addWidget(btn, 0, Qt.AlignBottom)
        lay.addLayout(top)

        f, l = card()
        l.addWidget(label("Words", "H2"))
        add = QHBoxLayout()
        self.word = QLineEdit(placeholderText="Add a word, e.g. Kubernetes, Priya, OpenAI")
        self.word.returnPressed.connect(self._add_word)
        b = QPushButton("Add")
        b.setObjectName("Primary")
        b.clicked.connect(self._add_word)
        add.addWidget(self.word, 1)
        add.addWidget(b)
        l.addLayout(add)
        self.chips = FlowLayoutWidget()
        l.addWidget(self.chips)
        self.suggest_title = label("Suggested from your dictations (click to add)", "Small")
        self.suggest_title.setToolTip("Names Utter has spelled more than one way. Adding one locks in that spelling.")
        l.addWidget(self.suggest_title)
        self.suggestions = FlowLayoutWidget()
        l.addWidget(self.suggestions)
        lay.addWidget(f)

        f2, l2 = card()
        l2.addWidget(label("Replacements", "H2"))
        l2.addWidget(label("When Utter hears the left side, it writes the right side.", "Small"))
        add2 = QHBoxLayout()
        self.src = QLineEdit(placeholderText="When I say...  (e.g. cloud code)")
        self.dst = QLineEdit(placeholderText="Write...  (e.g. Claude Code)")
        self.dst.returnPressed.connect(self._add_rep)
        b2 = QPushButton("Add")
        b2.setObjectName("Primary")
        b2.clicked.connect(self._add_rep)
        add2.addWidget(self.src, 1)
        add2.addWidget(label("→", "Muted"))
        add2.addWidget(self.dst, 1)
        add2.addWidget(b2)
        l2.addLayout(add2)
        self.reps = QVBoxLayout()
        l2.addLayout(self.reps)
        lay.addWidget(f2)
        lay.addStretch()
        self.refresh()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export dictionary", "utter-dictionary.json", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(export_vocab(settings.s))
        except OSError as e:
            QMessageBox.warning(self, "Export dictionary", f"Couldn't save the file:\n{e}")

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import dictionary", "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, encoding="utf-8-sig") as f:
                counts = import_vocab(settings.s, f.read())
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, "Import dictionary", f"Couldn't import the file:\n{e}")
            return
        settings.save()
        self.refresh()
        win = self.window()
        if hasattr(win, "snippets"):
            win.snippets.refresh()
        QMessageBox.information(self, "Import dictionary",
                                f"Added or updated {counts['dictionary']} words, {counts['replacements']} replacements "
                                f"and {counts['snippets']} snippets.")

    def _add_word(self) -> None:
        w = self.word.text().strip()
        if w and w not in settings.s.dictionary:
            settings.s.dictionary.append(w)
            settings.save()
        self.word.clear()
        self.refresh()

    def suggested_words(self) -> list[str]:
        history = getattr(self.app, "history", None)
        if history is None:
            return []
        known = list(settings.s.dictionary) + list(settings.s.replacements) + list(settings.s.replacements.values())
        return suggest_dictionary_words(history.raw_texts(), known)

    def _refresh_suggestions(self) -> None:
        def accept(w):
            if w not in settings.s.dictionary:
                settings.s.dictionary.append(w)
                settings.save()
            self.refresh()
        words = self.suggested_words()
        self.suggestions.set_items([("+  " + w, (lambda _=False, w=w: accept(w))) for w in words])
        self.suggest_title.setVisible(bool(words))
        self.suggestions.setVisible(bool(words))

    def _add_rep(self) -> None:
        a, b = self.src.text().strip(), self.dst.text().strip()
        if a and b:
            settings.s.replacements[a] = b
            settings.save()
            self.src.clear()
            self.dst.clear()
            self.src.setFocus()
        self.refresh()

    def refresh(self) -> None:
        def remove_word(w):
            settings.s.dictionary.remove(w)
            settings.save()
            self.refresh()
        self.chips.set_items([(w + "  ×", (lambda _=False, w=w: remove_word(w))) for w in settings.s.dictionary],
                             empty="No words yet.")
        self._refresh_suggestions()
        while self.reps.count():
            it = self.reps.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for a, b in settings.s.replacements.items():
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 2, 0, 2)
            h.addWidget(label(a), 1)
            h.addWidget(label("→", "Muted"))
            h.addWidget(label(f"<b>{b}</b>"), 1)
            x = QPushButton("Remove")
            x.setObjectName("Ghost")
            x.clicked.connect(lambda _=False, a=a: (settings.s.replacements.pop(a, None), settings.save(), self.refresh()))
            h.addWidget(x)
            self.reps.addWidget(w)


class FlowLayoutWidget(QWidget):
    """Simple wrapping row of chips."""

    def __init__(self) -> None:
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 4, 0, 0)
        self.grid.setHorizontalSpacing(6)
        self.grid.setVerticalSpacing(6)

    def set_items(self, items, empty: str = "") -> None:
        while self.grid.count():
            it = self.grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not items:
            self.grid.addWidget(label(empty, "Small"), 0, 0)
            return
        cols = 5
        for i, (text, cb) in enumerate(items):
            b = QPushButton(text)
            b.setObjectName("Chip")
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip("Click to remove")
            b.clicked.connect(cb)
            self.grid.addWidget(b, i // cols, i % cols, Qt.AlignLeft)
        self.grid.setColumnStretch(cols, 1)


class SnippetDialog(QDialog):
    def __init__(self, parent, trigger: str = "", text: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Snippet")
        self.setMinimumWidth(460)
        v = QVBoxLayout(self)
        v.addWidget(label("When I say", "H3"))
        self.trigger = QLineEdit(trigger, placeholderText="e.g. my calendar link")
        v.addWidget(self.trigger)
        v.addWidget(label("Insert", "H3"))
        self.text = QPlainTextEdit(text)
        self.text.setPlaceholderText("e.g. https://cal.com/you/30min")
        self.text.setMinimumHeight(120)
        v.addWidget(self.text)
        v.addWidget(label("Tip: {date}, {time} and {day} are filled in when the snippet is used.", "Muted"))
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)


class SnippetsPage(QWidget):
    def __init__(self, app) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner, lay = page_layout()
        outer.addWidget(scroll_page(inner))
        top = QHBoxLayout()
        tv = QVBoxLayout()
        tv.addWidget(label("Snippets", "H1"))
        tv.addWidget(label("Say a short cue, get the full text: links, addresses, sign-offs, prompts.", "Muted"))
        top.addLayout(tv, 1)
        b = QPushButton("+  New snippet")
        b.setObjectName("Primary")
        b.clicked.connect(lambda: self._edit())
        top.addWidget(b, 0, Qt.AlignBottom)
        lay.addLayout(top)
        self.box = QVBoxLayout()
        self.box.setSpacing(8)
        lay.addLayout(self.box)
        lay.addStretch()
        self.refresh()

    def _edit(self, trigger: str = "") -> None:
        d = SnippetDialog(self, trigger, settings.s.snippets.get(trigger, ""))
        if d.exec():
            t, x = d.trigger.text().strip(), d.text.toPlainText().strip()
            if t and x:
                if trigger and trigger != t:
                    settings.s.snippets.pop(trigger, None)
                settings.s.snippets[t] = x
                settings.save()
        self.refresh()

    def refresh(self) -> None:
        while self.box.count():
            it = self.box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not settings.s.snippets:
            self.box.addWidget(label('No snippets yet. Try one like "my email" → your email address.', "Muted"))
        for t, x in settings.s.snippets.items():
            f, l = card()
            h = QHBoxLayout()
            h.addWidget(label(f"<b>“{t}”</b>"), 1)
            e = QPushButton("Edit")
            e.setObjectName("Ghost")
            e.clicked.connect(lambda _=False, t=t: self._edit(t))
            r = QPushButton("Delete")
            r.setObjectName("Ghost")
            r.clicked.connect(lambda _=False, t=t: (settings.s.snippets.pop(t, None), settings.save(), self.refresh()))
            h.addWidget(e)
            h.addWidget(r)
            l.addLayout(h)
            l.addWidget(label(x if len(x) < 220 else x[:220] + "…", "Muted", wrap=True))
            self.box.addWidget(f)


def add_custom_app(cat: str, name: str) -> str:
    """Put an app (process name) in a category; it leaves any other category. Returns the saved name."""
    key = app_key(name)
    if not key or cat not in CATEGORIES:
        return ""
    apps = settings.s.custom_apps
    for c in list(apps):
        if key in apps[c] and c != cat:
            apps[c].remove(key)
    if key not in apps.setdefault(cat, []):
        apps[cat].append(key)
    settings.save()
    return key


def remove_custom_app(cat: str, name: str) -> None:
    apps = settings.s.custom_apps.get(cat, [])
    if name in apps:
        apps.remove(name)
        settings.save()


class StylePage(QWidget):
    def __init__(self, app) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner, lay = page_layout()
        outer.addWidget(scroll_page(inner))
        lay.addWidget(label("Style", "H1"))
        lay.addWidget(label("Utter sees which app you're in and writes in the right tone for it.", "Muted"))
        self.chips: dict[str, QHBoxLayout] = {}
        for cat in CATEGORIES:
            f, l = card()
            l.addWidget(label(CATEGORY_LABELS[cat], "H2"))
            apps = {"personal": "WhatsApp, Telegram, Instagram, Discord",
                    "work": "Slack, Teams, Notion, VS Code, ChatGPT, Claude",
                    "email": "Gmail, Outlook, Thunderbird",
                    "other": "Everything else"}[cat]
            l.addWidget(label(apps, "Small"))
            mine = QHBoxLayout()
            self.chips[cat] = mine
            l.addLayout(mine)
            add = QHBoxLayout()
            edit = QLineEdit(placeholderText="Add your own app, e.g. figma or signal.exe")
            btn = QPushButton("Add app")
            btn.setObjectName("Ghost")
            go = lambda _=False, c=cat, e=edit: self._add(c, e)
            btn.clicked.connect(go)
            edit.returnPressed.connect(go)
            add.addWidget(edit, 1)
            add.addWidget(btn)
            l.addLayout(add)
            self._chips(cat)
            h = QHBoxLayout()
            grp = QButtonGroup(self)
            for key, name, sub, sample in STYLE_OPTS:
                b = QPushButton()
                b.setObjectName("Option")
                b.setCheckable(True)
                b.setChecked(settings.s.styles.get(cat) == key)
                b.setCursor(Qt.PointingHandCursor)
                inner_l = QVBoxLayout(b)
                inner_l.setContentsMargins(14, 12, 14, 12)
                n = label(name)
                n.setStyleSheet("font-family:Georgia;font-size:18px;")
                inner_l.addWidget(n)
                inner_l.addWidget(label(sub, "Small"))
                s = label(sample, "Sample", wrap=True)
                inner_l.addWidget(s)
                for w in (n, s):
                    w.setAttribute(Qt.WA_TransparentForMouseEvents)
                b.setMinimumHeight(128)
                b.clicked.connect(lambda _=False, c=cat, k=key: self._set(c, k))
                grp.addButton(b)
                h.addWidget(b)
            l.addLayout(h)
            lay.addWidget(f)
        lay.addStretch()

    def _set(self, cat: str, key: str) -> None:
        settings.s.styles[cat] = key
        settings.save()

    def _add(self, cat: str, edit: QLineEdit) -> None:
        if add_custom_app(cat, edit.text()):
            edit.clear()
            for c in CATEGORIES:        # the app may have moved out of another category
                self._chips(c)

    def _remove(self, cat: str, name: str) -> None:
        remove_custom_app(cat, name)
        self._chips(cat)

    def _chips(self, cat: str) -> None:
        box = self.chips[cat]
        while box.count():
            it = box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        names = settings.s.custom_apps.get(cat, [])
        if not names:
            return
        box.addWidget(label("Your apps:", "Small"))
        for n in names:
            b = QPushButton(f"{n}  ✕")
            b.setObjectName("Ghost")
            b.setToolTip(f"Remove {n} from {CATEGORY_LABELS[cat]}")
            b.clicked.connect(lambda _=False, c=cat, n=n: self._remove(c, n))
            box.addWidget(b)
        box.addStretch()


class PresetDialog(QDialog):
    def __init__(self, parent, name: str = "", text: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Command preset")
        self.setMinimumWidth(460)
        v = QVBoxLayout(self)
        v.addWidget(label("When I say", "H3"))
        self.name = QLineEdit(name, placeholderText="e.g. shorter")
        v.addWidget(self.name)
        v.addWidget(label("Tell the AI", "H3"))
        self.text = QPlainTextEdit(text)
        self.text.setPlaceholderText("e.g. Make this shorter and more concise.")
        self.text.setMinimumHeight(90)
        v.addWidget(self.text)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)


class CommandPresetsBox(QWidget):
    """Settings list of Command Mode presets: say the short name, the AI gets the full instruction."""

    def __init__(self) -> None:
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        self.box = QVBoxLayout()
        self.box.setSpacing(4)
        v.addLayout(self.box)
        h = QHBoxLayout()
        add = QPushButton("+  Add preset")
        add.clicked.connect(lambda: self._edit())
        add.setToolTip("Add a short name and the instruction the AI should follow")
        reset = QPushButton("Reset to defaults")
        reset.setToolTip("Bring back the built-in presets and remove your own")
        reset.setObjectName("Ghost")
        reset.clicked.connect(self._reset)
        h.addWidget(add)
        h.addWidget(reset)
        h.addStretch()
        v.addLayout(h)
        self.refresh()

    def _edit(self, name: str = "") -> None:
        presets = settings.s.command_presets
        d = PresetDialog(self, name, presets.get(name, ""))
        if d.exec():
            n, x = d.name.text().strip(), d.text.toPlainText().strip()
            if n and x:
                if name and name != n:
                    presets.pop(name, None)
                presets[n] = x
                settings.save()
        self.refresh()

    def _remove(self, name: str) -> None:
        settings.s.command_presets.pop(name, None)
        settings.save()
        self.refresh()

    def _reset(self) -> None:
        settings.s.command_presets = dict(COMMAND_PRESETS)
        settings.save()
        self.refresh()

    def refresh(self) -> None:
        while self.box.count():
            it = self.box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not settings.s.command_presets:
            self.box.addWidget(label("No presets. Command Mode still follows whatever you say.", "Muted"))
        for n, x in settings.s.command_presets.items():
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 2, 0, 2)
            t = label(f"<b>“{n}”</b>")
            t.setToolTip(x)
            h.addWidget(t)
            h.addWidget(label(x if len(x) < 70 else x[:70] + "…", "Small"), 1)
            e = QPushButton("Edit")
            e.setObjectName("Ghost")
            e.setToolTip(f"Change the \"{n}\" preset")
            e.clicked.connect(lambda _=False, n=n: self._edit(n))
            r = QPushButton("Delete")
            r.setObjectName("Ghost")
            r.setToolTip(f"Remove the \"{n}\" preset")
            r.clicked.connect(lambda _=False, n=n: self._remove(n))
            h.addWidget(e)
            h.addWidget(r)
            self.box.addWidget(w)


class SettingsPage(QWidget):
    changed = Signal(str)
    key_result = Signal(str, bool)
    update_found = Signal(str, str)

    def __init__(self, app) -> None:
        super().__init__()
        self.app = app
        s = settings.s
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner, lay = page_layout()
        outer.addWidget(scroll_page(inner))
        lay.addWidget(label("Settings", "H1"))

        # --- shortcuts
        f, l = card()
        l.addWidget(label("Keyboard shortcuts", "H2"))
        self.hk_btn = QPushButton(pretty_combo(s.hotkey))
        self.hk_btn.clicked.connect(lambda: self._record("hotkey", self.hk_btn))
        l.addWidget(row("Push to talk", "Hold to dictate, release to insert. Tap Space while holding for hands-free.",
                        self.hk_btn))
        self.cmd_btn = QPushButton(pretty_combo(s.command_hotkey))
        self.cmd_btn.clicked.connect(lambda: self._record("command_hotkey", self.cmd_btn))
        l.addWidget(row("Command Mode", "Select text, hold this and say \"make it shorter\", \"translate to Hindi\"... "
                        "With nothing selected it writes for you. Needs AI enabled below.", self.cmd_btn))
        self.rp_btn = QPushButton(pretty_combo(s.repaste_hotkey))
        self.rp_btn.clicked.connect(lambda: self._record("repaste_hotkey", self.rp_btn))
        l.addWidget(row("Paste last again", "Press to paste your last dictation again, e.g. if it went "
                        "into the wrong box.", self.rp_btn))
        lay.addWidget(f)

        # --- speech
        f, l = card()
        l.addWidget(label("Speech recognition", "H2"))
        self.engine = QComboBox()
        self.engine.addItem("Groq cloud - instant + most accurate (free key)", "groq")
        self.engine.addItem("On this PC only - private, offline, slower", "local")
        self.engine.setCurrentIndex(0 if s.engine == "groq" else 1)
        self.engine.currentIndexChanged.connect(self._engine_changed)
        l.addWidget(row("Engine", "", self.engine,
                        tip="Groq sends your audio to Groq's servers for fast, accurate text. "
                            "On this PC keeps everything offline but is slower."))
        self.model = QComboBox()
        for k, v in LOCAL_MODELS:
            self.model.addItem(v, k)
        # an unknown name (old or hand-edited settings.json) shows the default instead of crashing the page
        i = self.model.findData(s.local_model)
        self.model.setCurrentIndex(i if i >= 0 else self.model.findData("base"))
        self.model.currentIndexChanged.connect(self._model_changed)
        self.model_row = row("Local model", "Used offline or when no Groq key is set. Bigger = more accurate, slower.", self.model)
        l.addWidget(self.model_row)
        self.key = QLineEdit(s.groq_api_key, placeholderText="gsk_...")
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setMinimumWidth(260)
        self._key_timer = QTimer(self, singleShot=True, interval=500, timeout=self._key_changed)
        self.key.textChanged.connect(lambda: self._key_timer.start())   # saves while you paste, no Enter needed
        self.key.editingFinished.connect(self._key_changed)
        key_box = QWidget()
        kb = QHBoxLayout(key_box)
        kb.setContentsMargins(0, 0, 0, 0)
        kb.addWidget(self.key)
        self.key.setToolTip("Your Groq key is saved only on this PC.")
        self.key_test = QPushButton("Test key")
        self.key_test.setToolTip("Check that the key works with Groq")
        self.key_test.clicked.connect(self._test_key)
        kb.addWidget(self.key_test)
        self.key_row = row("Groq API key", "Free at console.groq.com → API Keys. Also powers AI cleanup.", key_box)
        l.addWidget(self.key_row)
        self.key_status = label("Saved ✓  - press Test key to check it" if s.groq_api_key else
                                "No key yet - dictation runs on this PC (slower)", "Small")
        l.addWidget(self.key_status)
        self.key_result.connect(self._key_tested)
        self.lang = QComboBox()
        for k, v in LANGUAGES:
            self.lang.addItem(v, k)
        self.lang.setCurrentIndex(max(0, [k for k, _ in LANGUAGES].index(s.language) if s.language in dict(LANGUAGES) else 0))
        self.lang.currentIndexChanged.connect(lambda: self._set("language", self.lang.currentData()))
        l.addWidget(row("Language", "Speak Hindi? Pick Hinglish - Auto-detect often hears an Indian accent as English and translates.", self.lang))
        self.roman = Toggle(s.roman_hindi)
        self.roman.toggled.connect(lambda v: self._set("roman_hindi", v))
        l.addWidget(row("Hindi in Hinglish letters", "Writes \"main kal aaunga\" instead of \"मैं कल आऊंगा\". "
                        "Uses your Groq key.", self.roman))
        self.hinglish = Toggle(s.hinglish_spellings)
        self.hinglish.toggled.connect(lambda v: self._set("hinglish_spellings", v))
        l.addWidget(row("Tidy Hinglish spellings", "Writes one spelling for common words: \"nahin\" → \"nahi\", "
                        "\"bohot\" → \"bahut\", \"thik\" → \"theek\".", self.hinglish))
        lay.addWidget(f)
        self._engine_changed(fire=False)

        # --- microphone
        f, l = card()
        l.addWidget(label("Microphone", "H2"))
        from ..audio import list_input_devices
        self.mic = QComboBox()
        self.mic.addItem("System default", "")
        for n in list_input_devices():
            self.mic.addItem(n, n)
        i = self.mic.findData(s.mic_device)
        self.mic.setCurrentIndex(max(0, i))
        self.mic.setMaximumWidth(320)
        self.mic.currentIndexChanged.connect(lambda: self._set("mic_device", self.mic.currentData()))
        l.addWidget(row("Input device", "", self.mic,
                        tip="The microphone Utter listens to. System default follows your Windows sound settings."))
        mt = QHBoxLayout()
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.test_btn = QPushButton("Test mic")
        self.test_btn.setCheckable(True)
        self.test_btn.setToolTip("Speak and watch the bar move to check your microphone")
        self.meter.setToolTip("Microphone level while Test mic is on")
        self.test_btn.toggled.connect(self._test_mic)
        mt.addWidget(self.meter, 1)
        mt.addWidget(self.test_btn)
        l.addLayout(mt)
        lay.addWidget(f)

        # --- try it here
        f, l = card()
        l.addWidget(label("Test dictation", "H2"))
        l.addWidget(label("Try Utter without switching apps. Your words land in this box only.", "Small", wrap=True))
        self.try_box = QPlainTextEdit()
        self.try_box.setFixedHeight(90)
        self.try_box.setToolTip("Dictations made while this box has the cursor are typed here")
        l.addWidget(self.try_box)
        try_clear = QPushButton("Clear")
        try_clear.setObjectName("Ghost")
        try_clear.setToolTip("Empty the test box")
        try_clear.clicked.connect(self.try_box.clear)
        tr = QHBoxLayout()
        tr.addStretch()
        tr.addWidget(try_clear)
        l.addLayout(tr)
        self._refresh_try_hint()
        lay.addWidget(f)

        # --- AI
        f, l = card()
        l.addWidget(label("AI editing", "H2"))
        self.polish = Toggle(s.ai_polish)
        self.polish.toggled.connect(lambda v: self._set("ai_polish", v))
        l.addWidget(row("Smart cleanup", "Fixes self-corrections (\"5, no wait, 6\" → \"6\"), grammar and lists. "
                        "Adds a short delay.", self.polish))
        self.provider = QComboBox()
        self.provider.addItem("Groq - fast, uses the same free key", "groq")
        self.provider.addItem("Ollama - runs on this PC", "ollama")
        self.provider.setCurrentIndex(0 if s.ai_provider == "groq" else 1)
        self.provider.currentIndexChanged.connect(lambda: self._set("ai_provider", self.provider.currentData()))
        l.addWidget(row("AI provider", "", self.provider,
                        tip="Which AI does Smart cleanup and Command Mode: Groq online, or Ollama on this PC."))
        self.ollama = QLineEdit(s.ollama_model)
        self.ollama.editingFinished.connect(lambda: self._set("ollama_model", self.ollama.text().strip()))
        l.addWidget(row("Ollama model", "Install Ollama, then run:  ollama pull qwen2.5:3b", self.ollama))
        lay.addWidget(f)

        # --- command presets
        f, l = card()
        l.addWidget(label("Command Mode presets", "H2"))
        l.addWidget(label("Select text, hold the Command Mode keys and say a preset name, e.g. \"shorter\" or "
                          "\"make it more formal\". Utter sends the full instruction to the AI.", "Small", wrap=True))
        self.presets = CommandPresetsBox()
        l.addWidget(self.presets)
        lay.addWidget(f)

        # --- general
        f, l = card()
        l.addWidget(label("General", "H2"))
        self.toggles = {}
        for key, title, sub in (
                ("remove_fillers", "Remove filler words", "Drops um, uh, hmm and repeated words."),
                ("voice_commands", "Voice commands", "Say \"new line\", \"new paragraph\", \"bullet point\" or \"scratch that\"."),
                ("spoken_punctuation", "Spoken punctuation",
                 "Say \"comma\", \"full stop\", \"question mark\" or \"exclamation mark\"."),
                ("sounds", "Sounds", "A soft chime when dictation starts and stops."),
                ("show_idle_pill", "Show the Utter bar", "Keep the small pill visible on screen."),
                ("restore_clipboard", "Keep my clipboard", "Put back what you had copied after inserting text."),
                ("instant_start", "Instant start",
                 "Keep the microphone open so the moment just before the shortcut is heard too. "
                 "Windows shows the mic as in use while this is on."),
                ("launch_at_startup", "Launch at startup", "Start Utter when you sign in to Windows.")):
            t = Toggle(getattr(s, key))
            t.toggled.connect(lambda v, k=key: self._set(k, v))
            self.toggles[key] = t
            l.addWidget(row(title, sub, t))
        self.pill_pos = QComboBox()
        self.pill_pos.addItem("Bottom centre", "bottom")
        self.pill_pos.addItem("Top centre", "top")
        self.pill_pos.setCurrentIndex(1 if s.pill_position == "top" else 0)
        self.pill_pos.currentIndexChanged.connect(lambda: self._set("pill_position", self.pill_pos.currentData()))
        l.addWidget(row("Bar position", "Where the Utter bar sits on your screen.", self.pill_pos))
        self.rec_limit = QComboBox()
        choices = list(RECORD_LIMIT_CHOICES)
        if s.max_record_minutes not in choices and isinstance(s.max_record_minutes, int):
            choices = sorted(choices + [s.max_record_minutes])   # keep a hand-edited value selectable
        for m in choices:
            self.rec_limit.addItem(f"{m} minutes", m)
        i = self.rec_limit.findData(s.max_record_minutes)
        self.rec_limit.setCurrentIndex(i if i >= 0 else self.rec_limit.findData(6))
        self.rec_limit.currentIndexChanged.connect(
            lambda: self._set("max_record_minutes", self.rec_limit.currentData()))
        l.addWidget(row("Maximum recording length", "Recording stops and is typed out by itself after this long.",
                        self.rec_limit))
        reset = QPushButton("Reset to defaults")
        reset.setObjectName("Ghost")
        reset.clicked.connect(self._ask_reset)
        l.addWidget(row("Reset settings", "Puts every setting on this page back to how it started. Keeps your "
                        "Groq key, dictionary, snippets, styles and history.", reset))
        lay.addWidget(f)

        # --- speed
        f, l = card()
        l.addWidget(label("Speed", "H2"))
        self.speed = label("", "H3", wrap=True)
        l.addWidget(label("Average time per step for your dictations since Utter started.", "Small", wrap=True))
        l.addWidget(self.speed)
        self.refresh_speed()
        lay.addWidget(f)

        # --- about
        f, l = card()
        l.addWidget(label("About", "H2"))
        self.version_label = label(f"Utter {__version__}", "H3")
        l.addWidget(self.version_label)
        l.addWidget(label("Free voice dictation for Windows. MIT licence.", "Small", wrap=True))
        src = label(f'<a href="{REPO_URL}">Source code and updates on GitHub</a>', "Small")
        src.setOpenExternalLinks(True)
        l.addWidget(src)
        self.update_label = label("", "Small", wrap=True)
        self.update_label.setOpenExternalLinks(True)
        self.update_label.setVisible(False)
        l.addWidget(self.update_label)
        self.update_found.connect(self.show_update)
        lay.addWidget(f)
        lay.addStretch()

        self._mic_timer = QTimer(self, interval=40, timeout=self._poll_level)
        self._level = 0.0

    # ----------------------------------------------------------------
    def check_for_updates(self) -> None:
        """Ask GitHub for a newer release in the background; shows a note if there is one."""
        def work():
            from .. import updates
            found = updates.latest_release()
            if found:
                self.update_found.emit(*found)
        import threading
        threading.Thread(target=work, daemon=True).start()

    def show_update(self, tag: str, url: str) -> None:
        self.update_label.setText(f'Update available: <a href="{url}">Utter {tag}</a>')
        self.update_label.setStyleSheet("color:#1E8E3E;")
        self.update_label.setVisible(True)

    def refresh_speed(self) -> None:
        timings = getattr(self.app, "timings", None)
        text = timings.summary() if isinstance(timings, StageTimes) else ""
        self.speed.setText(text or "No dictations yet this session.")

    def _set(self, key: str, value) -> None:
        setattr(settings.s, key, value)
        settings.save()
        self.changed.emit(key)

    def _ask_reset(self) -> None:
        box = QMessageBox(QMessageBox.Question, "Reset to defaults",
                          "Put all settings back to their defaults?\nYour Groq key, dictionary, snippets "
                          "and styles are kept.", QMessageBox.Yes | QMessageBox.Cancel, self)
        also = QCheckBox("Also delete my dictation history")
        box.setCheckBox(also)
        if box.exec() == QMessageBox.Yes:
            self.reset_settings(clear_history=also.isChecked())

    def reset_settings(self, clear_history: bool = False) -> list[str]:
        """Reset preferences, update the controls and tell the app what changed. History is only
        deleted when asked."""
        changed = reset_to_defaults(settings.s)
        settings.save()
        if clear_history and getattr(self.app, "history", None) is not None:
            self.app.history.clear()
        self._sync_controls()
        for k in changed:
            self.changed.emit(k)
        return changed

    def _refresh_try_hint(self) -> None:
        self.try_box.setPlaceholderText(f"Click here, then hold {pretty_combo(settings.s.hotkey)} and speak…")

    def take_dictation(self, text: str) -> bool:
        """Type a finished dictation into the test box when it has the cursor. Returns True if it did."""
        if not text or not self.try_box.hasFocus():
            return False
        cur = self.try_box.textCursor()
        before = self.try_box.toPlainText()[:cur.selectionStart()]
        if before and not before[-1].isspace() and not text[0].isspace():
            text = " " + text
        cur.insertText(text)
        self.try_box.setTextCursor(cur)
        return True

    def _sync_controls(self) -> None:
        """Show the current settings in every control without firing their change handlers."""
        s = settings.s
        combos = ((self.engine, s.engine), (self.model, s.local_model), (self.lang, s.language),
                  (self.mic, s.mic_device), (self.provider, s.ai_provider), (self.pill_pos, s.pill_position),
                  (self.rec_limit, s.max_record_minutes))
        for combo, value in combos:
            combo.blockSignals(True)
            combo.setCurrentIndex(max(0, combo.findData(value)))
            combo.blockSignals(False)
        toggles = dict(self.toggles, roman_hindi=self.roman, hinglish_spellings=self.hinglish, ai_polish=self.polish)
        for key, t in toggles.items():
            t.blockSignals(True)
            t.setChecked(getattr(s, key))
            t.blockSignals(False)
        self.ollama.setText(s.ollama_model)
        self.hk_btn.setText(pretty_combo(s.hotkey))
        self.cmd_btn.setText(pretty_combo(s.command_hotkey))
        self.rp_btn.setText(pretty_combo(s.repaste_hotkey))
        self._refresh_try_hint()
        self.presets.refresh()

    def _engine_changed(self, *_a, fire: bool = True) -> None:
        self.model_row.setVisible(True)
        if fire:
            self._set("engine", self.engine.currentData())

    def _model_changed(self) -> None:
        self._set("local_model", self.model.currentData())

    def _key_changed(self) -> None:
        k = self.key.text().strip()
        if k == settings.s.groq_api_key:
            return
        self._set("groq_api_key", k)
        self.key_status.setText("Saved ✓  - press Test key to check it" if k else "Key removed")

    def _test_key(self) -> None:
        self._key_changed()
        k = settings.s.groq_api_key
        if not k:
            self.key_status.setText("Paste your key first")
            return
        self.key_test.setEnabled(False)
        self.key_status.setText("Checking…")

        def work():
            from .. import net
            try:
                r = net.groq_session().get("https://api.groq.com/openai/v1/models",
                                           headers={"Authorization": f"Bearer {k}"}, timeout=10)
                if r.ok:
                    self.key_result.emit("Key works ✓  Dictation now uses Groq (fast)", True)
                elif r.status_code == 401:
                    self.key_result.emit("Key is wrong - copy it again from console.groq.com", False)
                else:
                    self.key_result.emit(f"Groq said {r.status_code} - try again in a minute", False)
            except Exception:
                self.key_result.emit("No internet connection to Groq", False)
        import threading
        threading.Thread(target=work, daemon=True).start()

    def _key_tested(self, text: str, ok: bool) -> None:
        self.key_test.setEnabled(True)
        self.key_status.setText(text)
        self.key_status.setStyleSheet("color:#1E8E3E;" if ok else "color:#C5221F;")

    def _record(self, key: str, btn: QPushButton) -> None:
        btn.setText("Press keys...")

        def done(combo: str):
            # called from the keyboard thread -> hop to the UI thread
            QTimer.singleShot(0, self, lambda: self._recorded(key, btn, combo))
        self.app.hotkeys.capture_cb = done

    def _recorded(self, key: str, btn: QPushButton, combo: str) -> None:
        if len(combo.split("+")) < 2 and combo not in ("caps lock", "right alt", "right ctrl", "f8", "f9", "f10"):
            QMessageBox.information(self, "Shortcut", "Use at least two keys (e.g. Ctrl + Win) so it doesn't clash "
                                                       "with normal typing.")
            btn.setText(pretty_combo(getattr(settings.s, key)))
            return
        btn.setText(pretty_combo(combo))
        self._set(key, combo)
        self._refresh_try_hint()

    def _test_mic(self, on: bool) -> None:
        if on:
            try:
                self.app.recorder.on_level = lambda v: setattr(self, "_level", v)
                self.app.recorder.start(settings.s.mic_device)
                self._mic_timer.start()
                self.test_btn.setText("Stop")
            except Exception as e:
                self.test_btn.setChecked(False)
                if system.microphone_blocked():
                    ask = QMessageBox.warning(
                        self, "Microphone",
                        "Windows is blocking the microphone for desktop apps.\n\n"
                        "Open Privacy settings and turn on microphone access, "
                        "including \"Let desktop apps access your microphone\".",
                        QMessageBox.Open | QMessageBox.Cancel)
                    if ask == QMessageBox.Open:
                        QDesktopServices.openUrl(QUrl(system.MIC_PRIVACY_URL))
                else:
                    QMessageBox.warning(self, "Microphone", f"Couldn't open the microphone:\n{e}")
        else:
            self._mic_timer.stop()
            self.app.recorder.stop(discard=True)
            self.app.recorder.on_level = self.app.on_level
            self.app._warm_mic()
            self.meter.setValue(0)
            self.test_btn.setText("Test mic")

    def _poll_level(self) -> None:
        self.meter.setValue(int(self._level * 100))


# ---------------------------------------------------------------- window
class MainWindow(QMainWindow):
    def __init__(self, app) -> None:
        super().__init__()
        self.app = app
        self.setWindowTitle("Utter")
        self.setWindowIcon(app_icon())
        self.resize(1060, 720)
        self.setMinimumSize(880, 600)

        root = QWidget()
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(220)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(14, 18, 14, 18)
        sv.setSpacing(4)
        brand = QHBoxLayout()
        lg = QLabel()
        lg.setPixmap(logo_pixmap(30))
        brand.addWidget(lg)
        brand.addWidget(label("Utter", "Brand"))
        brand.addStretch()
        sv.addLayout(brand)
        sv.addSpacing(18)

        self.stack = QStackedWidget()
        self.home = HomePage(app)
        self.dictionary = DictionaryPage(app)
        self.snippets = SnippetsPage(app)
        self.style_page = StylePage(app)
        self.settings_page = SettingsPage(app)
        grp = QButtonGroup(self)
        self.nav = []
        for i, (name, page) in enumerate((("Home", self.home), ("Dictionary", self.dictionary),
                                          ("Snippets", self.snippets), ("Style", self.style_page),
                                          ("Settings", self.settings_page))):
            self.stack.addWidget(page)
            b = QPushButton(name)
            b.setObjectName("NavBtn")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, i=i: self.go(i))
            grp.addButton(b)
            sv.addWidget(b)
            self.nav.append(b)
        sv.addStretch()
        self.status = label("", "Small", wrap=True)
        sv.addWidget(self.status)
        h.addWidget(side)
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.go(0)

    def go(self, i: int) -> None:
        self.stack.setCurrentIndex(i)
        self.nav[i].setChecked(True)
        if i == 0:
            self.home.refresh()
        elif i == 1:
            self.dictionary.refresh()  # pick up new name suggestions from recent dictations
        elif i == 4:
            self.settings_page.refresh_speed()

    def set_status(self, text: str) -> None:
        self.status.setText(text)

    def closeEvent(self, e) -> None:
        # closing the window keeps Utter running in the tray, like Flow
        e.ignore()
        self.hide()
        self.app.tray_hint()
