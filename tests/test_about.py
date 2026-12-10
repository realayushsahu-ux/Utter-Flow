"""Version number and the About card in Settings."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import re
from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

import utter


def test_version_looks_like_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", utter.__version__)


def test_repo_url_is_https_github():
    assert utter.REPO_URL.startswith("https://github.com/")


def test_settings_page_shows_version_and_link():
    QApplication.instance() or QApplication([])
    from PySide6.QtWidgets import QLabel

    from utter.ui.main_window import SettingsPage
    page = SettingsPage(SimpleNamespace())
    assert page.version_label.text() == f"Utter {utter.__version__}"
    links = [lb for lb in page.findChildren(QLabel) if utter.REPO_URL in lb.text()]
    assert links and links[0].openExternalLinks()
