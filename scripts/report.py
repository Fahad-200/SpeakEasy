def build_report(metrics, trend_label, input_file, output_video):
    dur = metrics["total_duration"]
    mins = int(dur // 60)
    secs = int(dur % 60)

    lines = []
    lines.append("=" * 56)
    lines.append("  SpeakEasy Report — Local Speech Fluency Coach")
    lines.append("=" * 56)
    lines.append("")
    lines.append(f"  File:            {input_file}")
    lines.append(f"  Duration:        {mins}m {secs}s")
    lines.append(f"  Words:           {metrics['total_words']} ({metrics['words_per_minute']} wpm)")
    lines.append("")

    score = metrics["fluency_score"] * 100
    prev_change = ""

    trend_icon = ""
    if trend_label == "improving":
        trend_icon = " \u2705"
        prev_change = f" (up from previous session)"
    elif trend_label == "declining":
        trend_icon = " \u26a0\ufe0f"
        prev_change = f" (down from previous session)"
    elif trend_label == "stable":
        prev_change = " (stable)"

    lines.append(f"  Fluency Score:   {score:.1f}%{prev_change}{trend_icon}")
    lines.append(f"    - {metrics['fluent_count']} fluent words ({metrics['fluent_count'] / metrics['total_words'] * 100:.1f}%)")
    lines.append(f"    - {metrics['disfluent_count']} disfluent words ({metrics['disfluent_count'] / metrics['total_words'] * 100:.1f}%)")
    lines.append("")

    lines.append(f"  Filler Words:    {metrics['filler_count']} ({metrics['fillers_per_minute']} per minute)")
    filler_bd = metrics.get("filler_breakdown", {})
    if filler_bd:
        for word, count in sorted(filler_bd.items(), key=lambda x: -x[1]):
            lines.append(f"    - \"{word}\": {count}")
    lines.append("")

    lines.append(f"  Longest Fluent Streak:  {metrics['longest_fluent_streak']} words")
    lines.append(f"  Speaking Rate Variance: {metrics['gap_std']}s" + _gap_std_comment(metrics['gap_std']))
    lines.append("")

    if trend_label:
        lines.append(f"  Trend: {trend_label.capitalize()}{trend_icon}")
    lines.append("")

    if output_video:
        lines.append(f"  Heatmap Video:   {output_video}")
    lines.append("")
    lines.append("  Disclaimer: This is a coaching tool, not a clinical diagnosis.")
    lines.append("  SpeakEasy runs entirely offline. No data leaves your machine.")
    lines.append("=" * 56)

    return "\n".join(lines)


def _gap_std_comment(val):
    if val < 0.15:
        return " (smooth rhythm)"
    elif val < 0.30:
        return " (slight unevenness)"
    else:
        return " (hesitant / uneven speech)"


def print_report(metrics, trend_label, input_file, output_video):
    report = build_report(metrics, trend_label, input_file, output_video)
    print(report)
