"""Dictation history + stats (words, WPM, streak) in SQLite."""
from __future__ import annotations

import datetime as dt
import sqlite3
import threading
import time

from .config import DB_FILE


class History:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.db = sqlite3.connect(DB_FILE, check_same_thread=False)
        self.db.execute("""CREATE TABLE IF NOT EXISTS dictations(
            id INTEGER PRIMARY KEY, ts REAL, app TEXT, mode TEXT,
            raw TEXT, final TEXT, words INTEGER, seconds REAL)""")
        self.db.commit()

    def add(self, app: str, mode: str, raw: str, final: str, seconds: float) -> None:
        with self._lock:
            self.db.execute(
                "INSERT INTO dictations(ts, app, mode, raw, final, words, seconds) VALUES(?,?,?,?,?,?,?)",
                (time.time(), app, mode, raw, final, len(final.split()), seconds))
            self.db.commit()

    def recent(self, limit: int = 200, query: str = "") -> list[tuple]:
        """Newest first: (id, ts, app, final, raw). The search matches the cleaned or the raw text."""
        with self._lock:
            if query:
                return self.db.execute(
                    "SELECT id, ts, app, final, raw FROM dictations WHERE final LIKE ? OR raw LIKE ? "
                    "ORDER BY ts DESC LIMIT ?",
                    (f"%{query}%", f"%{query}%", limit)).fetchall()
            return self.db.execute(
                "SELECT id, ts, app, final, raw FROM dictations ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()

    def delete(self, rid: int) -> None:
        with self._lock:
            self.db.execute("DELETE FROM dictations WHERE id=?", (rid,))
            self.db.commit()

    def clear(self) -> None:
        with self._lock:
            self.db.execute("DELETE FROM dictations")
            self.db.commit()

    def daily_words(self, days: int = 7) -> list[tuple[dt.date, int]]:
        """Words dictated per day for the last `days` days, oldest first, today last (0 for quiet days)."""
        today = dt.date.today()
        start = today - dt.timedelta(days=days - 1)
        since = time.mktime(start.timetuple())
        with self._lock:
            rows = self.db.execute("SELECT ts, words FROM dictations WHERE ts>=?", (since,)).fetchall()
        totals = {start + dt.timedelta(days=i): 0 for i in range(days)}
        for ts, words in rows:
            d = dt.date.fromtimestamp(ts)
            if d in totals:
                totals[d] += words or 0
        return list(totals.items())

    def stats(self) -> dict:
        with self._lock:
            words, secs, n = self.db.execute(
                "SELECT COALESCE(SUM(words),0), COALESCE(SUM(seconds),0), COUNT(*) FROM dictations").fetchone()
            week_ago = time.time() - 7 * 86400
            week = self.db.execute("SELECT COALESCE(SUM(words),0) FROM dictations WHERE ts>?",
                                   (week_ago,)).fetchone()[0]
            days = {dt.date.fromtimestamp(r[0]) for r in self.db.execute("SELECT ts FROM dictations")}
        streak, d = 0, dt.date.today()
        if d not in days:
            d -= dt.timedelta(days=1)
        while d in days:
            streak += 1
            d -= dt.timedelta(days=1)
        wpm = round(words / (secs / 60)) if secs > 5 else 0
        # typing ~40 wpm -> time saved
        saved_min = max(0, words / 40 - secs / 60)
        return {"words": words, "wpm": wpm, "streak": streak, "count": n,
                "week": week, "saved_min": saved_min}
