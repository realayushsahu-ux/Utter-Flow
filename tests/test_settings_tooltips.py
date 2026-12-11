"""Every control on the Settings page explains itself with a tooltip."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

from PySide6.QtWidgets import QAbstractButton, QApplication, QComboBox, QLineEdit, QWidget


def _page():
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    return SettingsPage(SimpleNamespace(history=None))


def test_every_settings_control_has_a_tooltip():
    page = _page()
    controls = [w for w in page.findChildren(QWidget)
                if isinstance(w, (QAbstractButton, QComboBox, QLineEdit))
                and not isinstance(w.parent(), QComboBox)]
    assert len(controls) > 15
    missing = [w.text() if hasattr(w, "text") else type(w).__name__
               for w in controls if not w.toolTip().strip()]
    assert not missing, f"controls without a tooltip: {missing}"


def test_row_uses_hint_and_keeps_existing_tooltip():
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import row
    b = QLineEdit()
    r = row("Title", "Demo hint", b)
    assert r.toolTip() == b.toolTip() == "Demo hint"
    c = QLineEdit()
    c.setToolTip("Own tip")
    r2 = row("Title", "Demo hint", c, tip="Explicit tip")
    assert c.toolTip() == "Own tip" and r2.toolTip() == "Explicit tip"
