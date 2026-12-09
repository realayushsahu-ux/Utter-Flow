"""One shared HTTP session for Groq, so every call reuses the same warm TLS connection."""
from __future__ import annotations

import threading

import requests

_lock = threading.Lock()
_session: requests.Session | None = None


def groq_session() -> requests.Session:
    """The shared session for api.groq.com (created on first use, kept for the app's lifetime)."""
    global _session
    with _lock:
        if _session is None:
            s = requests.Session()
            adapter = requests.adapters.HTTPAdapter(pool_connections=1, pool_maxsize=4)
            s.mount("https://", adapter)
            _session = s
        return _session


def reset() -> None:
    """Close the shared session (a new one is made on the next call)."""
    global _session
    with _lock:
        if _session is not None:
            _session.close()
        _session = None
