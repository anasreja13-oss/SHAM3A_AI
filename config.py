"""Project paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
LOGS = ROOT / "logs"
STATE_DB = ROOT / "data" / "database" / "state.sqlite3"
