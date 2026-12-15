"""Look on GitHub for a newer Utter release (one small request, never blocks the UI)."""
from __future__ import annotations

import re

from . import REPO_URL, __version__

_API = REPO_URL.replace("https://github.com/", "https://api.github.com/repos/") + "/releases/latest"


def parse_version(tag: str) -> tuple[int, ...] | None:
    """'v1.2.3' / '1.2' -> (1, 2, 3) / (1, 2, 0); anything else -> None."""
    m = re.fullmatch(r"\s*v?(\d+)\.(\d+)(?:\.(\d+))?\s*", tag or "")
    if not m:
        return None
    return tuple(int(x or 0) for x in m.groups())


def is_newer(tag: str, current: str = __version__) -> bool:
    new, cur = parse_version(tag), parse_version(current)
    return bool(new and cur and new > cur)


def latest_release(get=None, current: str = __version__) -> tuple[str, str] | None:
    """(tag, page url) when GitHub has a release newer than `current`, else None.
    Network or parse problems also give None: an update note is never worth an error."""
    if get is None:
        import requests
        get = requests.get
    try:
        r = get(_API, headers={"Accept": "application/vnd.github+json"}, timeout=10)
        if not r.ok:
            return None
        data = r.json()
        if data.get("draft") or data.get("prerelease"):
            return None
        tag = str(data.get("tag_name", ""))
        if not is_newer(tag, current):
            return None
        url = str(data.get("html_url") or f"{REPO_URL}/releases/latest")
        if not url.startswith(REPO_URL + "/"):   # not a lookalike repo such as ".../Utter-Flow-copy"
            url = f"{REPO_URL}/releases/latest"
        return tag, url
    except Exception:
        return None
