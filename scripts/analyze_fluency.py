import json
import numpy as np

FILLER_SET = frozenset({
    "um", "uh", "uhh", "hmm", "ah", "er",
    "like", "you know", "basically", "actually",
    "literally", "sort of", "kind of", "well",
    "so", "right", "okay", "ok",
})

CONFIDENCE_THRESHOLD = 0.80


def load_whisper_json(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    words = []
    for seg in data.get("segments", []):
        for w in seg.get("words", []):
            words.append({
                "word": w["word"].strip(),
                "start": w["start"],
                "end": w["end"],
                "confidence": w.get("confidence", 0.0),
            })
    return words


def is_filler(word):
    return word.lower().strip(".,!?;:\"'-") in FILLER_SET


def is_disfluent(w):
    return w["confidence"] < CONFIDENCE_THRESHOLD or is_filler(w["word"])


def compute_fluency_score(words):
    if not words:
        return 0.0
    fluent = sum(1 for w in words if not is_disfluent(w))
    return fluent / len(words)


def analyze(words):
    if not words:
        return {
            "total_words": 0,
            "total_duration": 0.0,
            "fluent_count": 0,
            "disfluent_count": 0,
            "fluency_score": 0.0,
            "filler_count": 0,
            "filler_breakdown": {},
            "fillers_per_minute": 0.0,
            "words_per_minute": 0.0,
            "longest_fluent_streak": 0,
            "gap_std": 0.0,
            "disfluent_words": [],
        }

    total_duration = words[-1]["end"] - words[0]["start"]
    total = len(words)

    filler_words = [w for w in words if is_filler(w["word"])]
    filler_count = len(filler_words)

    filler_breakdown = {}
    for w in filler_words:
        key = w["word"].lower().strip(".,!?;:\"'-")
        filler_breakdown[key] = filler_breakdown.get(key, 0) + 1

    disfluent_words = []
    disfluent_count = 0
    for w in words:
        if is_disfluent(w):
            disfluent_count += 1
            disfluent_words.append(w)

    fluent_count = total - disfluent_count
    fluency_score = fluent_count / total

    longest_streak = 0
    current_streak = 0
    for w in words:
        if not is_disfluent(w):
            current_streak += 1
            if current_streak > longest_streak:
                longest_streak = current_streak
        else:
            current_streak = 0

    gaps = [words[i + 1]["start"] - words[i]["end"] for i in range(len(words) - 1)]
    gap_std = float(np.std(gaps)) if gaps else 0.0

    wpm = total / (total_duration / 60) if total_duration > 0 else 0.0
    fpm = filler_count / (total_duration / 60) if total_duration > 0 else 0.0

    return {
        "total_words": total,
        "total_duration": total_duration,
        "fluent_count": fluent_count,
        "disfluent_count": disfluent_count,
        "fluency_score": round(fluency_score, 4),
        "filler_count": filler_count,
        "filler_breakdown": filler_breakdown,
        "fillers_per_minute": round(fpm, 2),
        "words_per_minute": round(wpm, 1),
        "longest_fluent_streak": longest_streak,
        "gap_std": round(gap_std, 3),
        "disfluent_words": [
            {
                "word": w["word"],
                "start": w["start"],
                "end": w["end"],
                "confidence": w["confidence"],
                "reason": "filler" if is_filler(w["word"]) else "low_confidence",
            }
            for w in disfluent_words
        ],
    }
