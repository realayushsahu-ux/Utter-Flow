"""Tray "Open log folder": opens the log's folder, creating it first if missing."""
from pathlib import Path

from utter.app import open_log_folder


def test_opens_the_folder_as_a_local_url(tmp_path):
    seen = []
    folder = tmp_path / "Utter"
    assert open_log_folder(folder, opener=lambda url: seen.append(url) or True) is True
    assert folder.is_dir()
    assert len(seen) == 1 and seen[0].isLocalFile()
    assert Path(seen[0].toLocalFile()) == folder


def test_opener_failure_returns_false(tmp_path):
    def boom(url):
        raise OSError("no shell")
    assert open_log_folder(tmp_path, opener=boom) is False
