"""Utter voice dictation."""
import time as _time

# Taken as early as possible so the startup time in utter.log includes the heavy imports.
STARTED = _time.perf_counter()
