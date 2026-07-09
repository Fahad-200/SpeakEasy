import json
import os
from pathlib import Path

import numpy as np

HISTORY_DIR = Path.home() / ".speakeasy"
HISTORY_PATH = HISTORY_DIR / "history.json"

DEFAULT_HISTORY = {
    "sessions": [],
    "goal": {
        "target_fluency": 0.95,
        "target_fillers_per_minute": 2.0,
        "started": None,
    },
}


def _ensure_history_dir():
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)


def load_history():
    _ensure_history_dir()
    if HISTORY_PATH.exists():
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return dict(DEFAULT_HISTORY)


def save_history(history):
    _ensure_history_dir()
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def add_session(file_path, metrics, date=None):
    from datetime import date as dt_date
    if date is None:
        date = str(dt_date.today())

    history = load_history()

    session_num = len(history["sessions"]) + 1

    if history["goal"]["started"] is None:
        history["goal"]["started"] = date

    entry = {
        "session": session_num,
        "date": date,
        "file": os.path.basename(file_path),
        "duration": metrics["total_duration"],
        "fluency_score": metrics["fluency_score"],
        "fillers_per_minute": metrics["fillers_per_minute"],
        "words_per_minute": metrics["words_per_minute"],
        "longest_streak": metrics["longest_fluent_streak"],
    }

    history["sessions"].append(entry)
    _compute_trend(history)
    save_history(history)
    return history


def _compute_trend(history):
    sessions = history["sessions"]
    if len(sessions) < 2:
        history["trend"] = None
        history["trend_label"] = "not enough data"
        return

    x = np.array([s["session"] for s in sessions])
    y = np.array([s["fluency_score"] for s in sessions])

    slope, intercept = np.polyfit(x, y, 1)

    if slope > 0.005:
        label = "improving"
    elif slope < -0.005:
        label = "declining"
    else:
        label = "stable"

    history["trend"] = {
        "slope": round(slope, 4),
        "intercept": round(intercept, 4),
        "label": label,
    }
    history["trend_label"] = label
