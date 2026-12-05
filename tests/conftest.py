"""Run every test in a throwaway profile so tests never touch the real settings, API key or history."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["APPDATA"] = tempfile.mkdtemp(prefix="utter-tests-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
