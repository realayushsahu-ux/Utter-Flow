"""Update check against GitHub releases (network is always faked here)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace

import utter
from utter import updates


class FakeResp:
    def __init__(self, data, ok=True):
        self._data, self.ok = data, ok

    def json(self):
        return self._data


def fake_get(data, ok=True, calls=None):
    def get(url, **kw):
        if calls is not None:
            calls.append(url)
        return FakeResp(data, ok)
    return get


def test_parse_and_compare_versions():
    assert updates.parse_version("v1.2.3") == (1, 2, 3)
    assert updates.parse_version("2.0") == (2, 0, 0)
    assert updates.parse_version("nightly") is None
    assert updates.is_newer("v1.0.1", "1.0.0")
    assert updates.is_newer("1.10.0", "1.9.9")
    assert not updates.is_newer("v1.0.0", "1.0.0")
    assert not updates.is_newer("0.9.0", "1.0.0")
    assert not updates.is_newer("garbage", "1.0.0")


def test_newer_release_is_reported():
    calls = []
    page = utter.REPO_URL + "/releases/tag/v9.0.0"
    got = updates.latest_release(fake_get({"tag_name": "v9.0.0", "html_url": page}, calls=calls), "1.0.0")
    assert got == ("v9.0.0", page)
    assert calls == ["https://api.github.com/repos/" + utter.REPO_URL.split("github.com/")[1] + "/releases/latest"]


def test_no_note_for_same_old_draft_or_prerelease():
    assert updates.latest_release(fake_get({"tag_name": "v1.0.0"}), "1.0.0") is None
    assert updates.latest_release(fake_get({"tag_name": "v0.5.0"}), "1.0.0") is None
    assert updates.latest_release(fake_get({"tag_name": "v9.0.0", "prerelease": True}), "1.0.0") is None
    assert updates.latest_release(fake_get({"tag_name": "v9.0.0", "draft": True}), "1.0.0") is None


def test_errors_and_foreign_links_are_safe():
    assert updates.latest_release(fake_get({}, ok=False), "1.0.0") is None   # e.g. 404: no releases yet

    def boom(url, **kw):
        raise OSError("offline")
    assert updates.latest_release(boom, "1.0.0") is None
    got = updates.latest_release(fake_get({"tag_name": "v9.0.0", "html_url": "https://example.com/x"}), "1.0.0")
    assert got == ("v9.0.0", utter.REPO_URL + "/releases/latest")
    lookalike = utter.REPO_URL + "-copy/releases/tag/v9.0.0"   # another repo whose name only starts the same
    got = updates.latest_release(fake_get({"tag_name": "v9.0.0", "html_url": lookalike}), "1.0.0")
    assert got == ("v9.0.0", utter.REPO_URL + "/releases/latest")


def test_settings_page_shows_update_note():
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from utter.ui.main_window import SettingsPage
    page = SettingsPage(SimpleNamespace())
    assert not page.update_label.isVisibleTo(page)
    page.show_update("v9.0.0", utter.REPO_URL + "/releases/latest")
    assert page.update_label.isVisibleTo(page)
    assert "v9.0.0" in page.update_label.text() and page.update_label.openExternalLinks()
