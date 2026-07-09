import json

_FILLER_SET = frozenset({
    "um", "uh", "uhh", "hmm", "ah", "er",
    "like", "you know", "basically", "actually",
    "literally", "sort of", "kind of", "well",
    "so", "right", "okay", "ok",
})

ASS_HEADER = """[Script Info]
Title: SpeakEasy Fluency Heatmap
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,48,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,2.5,1.5,2,20,20,50,1
Style: Legend,Arial,28,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,1.5,1,2,20,20,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

COLOR_MAP = {
    "fluent": "&H0000FF00&",
    "mild": "&H0000FFFF&",
    "disfluent": "&H000080FF&",
    "severe": "&H000000FF&",
    "filler": "&H00FF00FF&",
}


def confidence_color(confidence, word_text):
    if word_text.lower().strip(".,!?;:\"'-") in _FILLER_SET:
        return COLOR_MAP["filler"], "filler"
    if confidence >= 0.95:
        return COLOR_MAP["fluent"], "fluent"
    if confidence >= 0.80:
        return COLOR_MAP["mild"], "mild"
    if confidence >= 0.50:
        return COLOR_MAP["disfluent"], "disfluent"
    return COLOR_MAP["severe"], "severe"


def format_ass_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_ass(transcript_path, output_path):
    with open(transcript_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    total_duration = data.get("segments", [{}])[-1].get("end", 0) if data.get("segments") else 0

    lines = [ASS_HEADER]

    legend_end = min(15.0, total_duration)
    legend_lines = [
        f"Dialogue: 0,0:00:01.00,{format_ass_time(legend_end)},Legend,,0,0,0,,"
        r"{\1c&H0000FF00&}■ Fluent  "
        r"{\1c&H0000FFFF&}■ Mild uncertainty  "
        r"{\1c&H000080FF&}■ Disfluent  "
        r"{\1c&H000000FF&}■ Severe  "
        r"{\1c&H00FF00FF&}■ Filler",
    ]
    lines.extend(legend_lines)

    for seg in data.get("segments", []):
        for w in seg.get("words", []):
            word_text = w["word"].strip()
            if not word_text:
                continue
            confidence = w.get("confidence", 0.0)
            color, _ = confidence_color(confidence, word_text)
            start = w["start"]
            end = w["end"]

            safe_word = word_text.replace("{", "\\{").replace("}", "\\}")
            line = (
                f"Dialogue: 0,{format_ass_time(start)},{format_ass_time(end)},Default,,0,0,0,,"
                f"{{\\1c{color}}}{safe_word}"
            )
            lines.append(line)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return output_path
