import json
from pathlib import Path
from datetime import date

DATA_DIR = Path.home() / ".pomodoro"
STATS_FILE = DATA_DIR / "stats.json"


def _ensure_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _load_raw():
    if not STATS_FILE.exists():
        return {}
    try:
        with open(STATS_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_raw(data):
    _ensure_dir()
    with open(STATS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def record_session():
    """Record one completed pomodoro session for today."""
    stats = _load_raw()
    today = date.today().isoformat()
    stats[today] = stats.get(today, 0) + 1
    _save_raw(stats)


def get_stats(days=7):
    """Return recent stats as a dict of date -> count."""
    stats = _load_raw()
    if not stats:
        return {}
    sorted_dates = sorted(stats.keys(), reverse=True)
    return {d: stats[d] for d in sorted_dates[:days]}
