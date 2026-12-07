"""Home "Last 7 days" chart: words per day, oldest first, quiet days as zero."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import datetime as dt
import time
from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from utter.store import History
from utter.ui.main_window import HomePage, WordsChart


def _at(day: dt.date, hour: int = 12) -> float:
    return time.mktime(dt.datetime.combine(day, dt.time(hour)).timetuple())


def test_daily_words_groups_by_day_and_fills_gaps():
    h = History()
    h.clear()
    today = dt.date.today()
    rows = [(today, "one two three"), (today, "four five"),
            (today - dt.timedelta(2), "hello there"), (today - dt.timedelta(9), "too old to count")]
    with h._lock:
        for d, text in rows:
            h.db.execute("INSERT INTO dictations(ts, app, mode, raw, final, words, seconds) VALUES(?,?,?,?,?,?,?)",
                         (_at(d), "Notepad", "dictate", text, text, len(text.split()), 1.0))
        h.db.commit()
    days = h.daily_words(7)
    assert [d for d, _w in days] == [today - dt.timedelta(6 - i) for i in range(7)]
    totals = dict(days)
    assert totals[today] == 5
    assert totals[today - dt.timedelta(2)] == 2
    assert sum(totals.values()) == 7
    h.clear()


def test_chart_paints_with_and_without_words():
    QApplication.instance() or QApplication([])
    today = dt.date.today()
    c = WordsChart()
    c.resize(500, 140)
    c.set_data([(today - dt.timedelta(6 - i), w) for i, w in enumerate([0, 12, 0, 1500, 40, 0, 7])])
    assert "1,500 words" in c.toolTip()
    c.grab()
    c.set_data([(today - dt.timedelta(6 - i), 0) for i in range(7)])
    c.grab()


def test_home_page_shows_week_total():
    QApplication.instance() or QApplication([])
    h = History()
    h.clear()
    h.add("Notepad", "dictate", "see you at the demo", "See you at the demo.", 2.0)
    page = HomePage(SimpleNamespace(history=h))
    page.refresh()
    assert page.week_total.text() == "5 words"
    assert len(page.chart.data) == 7 and page.chart.data[-1][1] == 5
    h.clear()
