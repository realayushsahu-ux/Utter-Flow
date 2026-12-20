"""Dictation history + stats (words, WPM, streak) in SQLite."""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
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
                # escape LIKE wildcards so "50%" or "my_file" are searched literally
                pat = "%" + re.sub(r"([!%_])", r"!\1", query) + "%"
                return self.db.execute(
                    "SELECT id, ts, app, final, raw FROM dictations "
                    "WHERE final LIKE ? ESCAPE '!' OR raw LIKE ? ESCAPE '!' ORDER BY ts DESC LIMIT ?",
                    (pat, pat, limit)).fetchall()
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

    def raw_texts(self, limit: int = 500) -> list[str]:
        """What Whisper heard (falls back to the cleaned text), newest first."""
        with self._lock:
            rows = self.db.execute("SELECT raw, final FROM dictations ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()
        return [raw or final or "" for raw, final in rows]

    def stats(self) -> dict:
        with self._lock:
            words, secs, n = self.db.execute(
                "SELECT COALESCE(SUM(words),0), COALESCE(SUM(seconds),0), COUNT(*) FROM dictations").fetchone()
            week_ago = time.time() - 7 * 86400
            week = self.db.execute("SELECT COALESCE(SUM(words),0) FROM dictations WHERE ts>?",
                                   (week_ago,)).fetchone()[0]
            # Command Mode text is written by the AI, so it says nothing about how fast you speak
            said, said_secs = self.db.execute(
                "SELECT COALESCE(SUM(words),0), COALESCE(SUM(seconds),0) FROM dictations "
                "WHERE mode IS NOT 'command'").fetchone()
            days = {dt.date.fromtimestamp(r[0]) for r in self.db.execute("SELECT ts FROM dictations")}
        streak, d = 0, dt.date.today()
        if d not in days:
            d -= dt.timedelta(days=1)
        while d in days:
            streak += 1
            d -= dt.timedelta(days=1)
        wpm = round(said / (said_secs / 60)) if said_secs > 5 else 0
        # typing ~40 wpm -> time saved
        saved_min = max(0, words / 40 - secs / 60)
        return {"words": words, "wpm": wpm, "streak": streak, "count": n,
                "week": week, "saved_min": saved_min}


_WORD = re.compile(r"[^\W\d_][\w'’-]*")


def _sound_key(word: str) -> str:
    """Rough spelling-independent key so 'Priyanka', 'Priyanca' and 'Pryanka' land together."""
    w = re.sub(r"[^a-z]", "", word.casefold())
    for a, b in (("ph", "f"), ("ck", "k"), ("c", "k"), ("q", "k"), ("z", "s"), ("y", "i"), ("w", "v"), ("h", "")):
        w = w.replace(a, b)
    w = re.sub(r"(.)\1+", r"\1", w)
    return w[:1] + re.sub(r"[aeiou]", "", w[1:])


def suggest_dictionary_words(texts: list[str], known: list[str] = (), min_count: int = 3,
                             limit: int = 8) -> list[str]:
    """Names that show up capitalised mid-sentence with two or more spellings (e.g. 'Priyanka' / 'Priyanca').

    Returns the most used spelling of each, most frequent first, skipping words already in `known`."""
    groups: dict[str, dict[str, int]] = {}
    for text in texts:
        for sentence in re.split(r"[.!?\n]+", text or ""):
            for i, m in enumerate(_WORD.finditer(sentence)):
                # "Priyanka's" is the name "Priyanka", not a new spelling of it
                w = re.sub(r"['’]s$", "", m.group()).strip("'’-")
                if i == 0 or len(w) < 3 or not w[0].isupper() or w.isupper() and len(w) < 4:
                    continue
                key = _sound_key(w)
                if len(key) >= 2:
                    variants = groups.setdefault(key, {})
                    variants[w] = variants.get(w, 0) + 1
    known_keys = {_sound_key(k) for k in known if k}
    found = []
    for key, variants in groups.items():
        total = sum(variants.values())
        if len(variants) < 2 or total < min_count or key in known_keys:
            continue
        best = max(variants.items(), key=lambda kv: (kv[1], kv[0]))[0]
        found.append((total, best))
    found.sort(key=lambda t: (-t[0], t[1]))
    return [w for _n, w in found[:limit]]


EXPORT_COLUMNS = ["date", "time", "app", "mode", "text", "original", "words", "seconds"]


def _export_fields(row: tuple) -> list:
    ts, app, mode, final, raw, words, seconds = row
    t = dt.datetime.fromtimestamp(ts)
    return [t.strftime("%Y-%m-%d"), t.strftime("%H:%M"), app or "", mode or "", final or "", raw or "",
            words or 0, round(seconds or 0, 1)]


def _csv_safe(value):
    """Excel reads a cell starting with = + - @ as a formula ("- Buy milk" shows #NAME?); a leading ' keeps it text."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def history_to_csv(rows: list[tuple]) -> str:
    """History rows (from History.export_rows) as CSV text with a header line."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(EXPORT_COLUMNS)
    for row in rows:
        w.writerow([_csv_safe(v) for v in _export_fields(row)])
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
