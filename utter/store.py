"""Dictation history + stats (words, WPM, streak) in SQLite."""
from __future__ import annotations

import csv
import datetime as dt
import io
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

    def export_rows(self) -> list[tuple]:
        """Every dictation, oldest first: (ts, app, mode, final, raw, words, seconds)."""
        with self._lock:
            return self.db.execute(
                "SELECT ts, app, mode, final, raw, words, seconds FROM dictations ORDER BY ts").fetchall()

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


EXPORT_COLUMNS = ["date", "time", "app", "mode", "text", "original", "words", "seconds"]


def _export_fields(row: tuple) -> list:
    ts, app, mode, final, raw, words, seconds = row
    t = dt.datetime.fromtimestamp(ts)
    return [t.strftime("%Y-%m-%d"), t.strftime("%H:%M"), app or "", mode or "", final or "", raw or "",
            words or 0, round(seconds or 0, 1)]


def history_to_csv(rows: list[tuple]) -> str:
    """History rows (from History.export_rows) as CSV text with a header line."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(EXPORT_COLUMNS)
    for row in rows:
        w.writerow(_export_fields(row))
    return out.getvalue()


def history_to_markdown(rows: list[tuple]) -> str:
    """History rows as a readable Markdown document, grouped by day."""
    lines = ["# Utter history", ""]
    last_day = None
    for row in rows:
        day, clock, app, _mode, final, _raw, _w, _s = _export_fields(row)
        if day != last_day:
            last_day = day
            lines += [f"## {day}", ""]
        lines.append(f"- **{clock}** · {app or 'Unknown app'}: {' '.join(final.split())}")
    if last_day is None:
        lines.append("_No dictations yet._")
    return "\n".join(lines) + "\n"


def export_history(rows: list[tuple], path: str) -> None:
    """Write rows to `path`: Markdown for .md, otherwise CSV (with a BOM so Excel reads Hindi/emoji right)."""
    if path.lower().endswith(".md"):
        with open(path, "w", encoding="utf-8") as f:
            f.write(history_to_markdown(rows))
    else:
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            f.write(history_to_csv(rows))
