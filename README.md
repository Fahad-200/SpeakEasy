# SpeakEasy

**Local Speech Fluency Coach** — uses Whisper's per-word confidence scores as a disfluency detector. No additional ML, no cloud uploads, no data leaves your machine.

80M people worldwide stutter. Millions more struggle with filler words ("um", "uh", "like"). Speech therapy costs $100–200/session. Cloud apps upload your voice. SpeakEasy runs entirely offline and costs nothing.

**The hack:** Whisper's confidence scores naturally drop on disfluent words — stutters, repetitions, and fillers all produce lower acoustic confidence. You don't need a stutter classifier. You just read the confidence values Whisper already outputs.

---

## Features

- **Disfluency detection** — compound classifier: confidence < 0.80 OR known filler word
- **Filler word frequency** — per-minute count of "um/uh/like/basically/actually" etc.
- **Fluent streak analysis** — longest continuous run of fluent words
- **Speaking rate variance** — std dev of gaps between words (smooth vs. hesitant rhythm)
- **Improvement trajectory** — linear regression across multiple sessions
- **Fluency heatmap video** — color-coded captions burned into your video (green = fluent, yellow = mild, orange = disfluent, red = severe, magenta = filler)
- **100% offline** — history stored in `~/.speakeasy/history.json`

---

## Installation

```bash
pip install openai-whisper numpy
```

Requires **ffmpeg** on your PATH ([ffmpeg.org](https://ffmpeg.org)).

Clone and run:

```bash
git clone https://github.com/Fahad-200/SpeakEasy.git
cd SpeakEasy
python speakeasy.py input.mp4
```

---

## Usage

```bash
python speakeasy.py input.mp4
python speakeasy.py --model small.en --trim-silence speech.wav
python speakeasy.py --no-video recording.m4a
```

| Argument | Default | Description |
|----------|---------|-------------|
| `input` | — | Audio/video file (any format ffmpeg can read) |
| `--model` | `base.en` | Whisper model: `tiny.en`, `base.en`, `small.en`, `medium.en`, `large` |
| `--output-dir` | `./speakeasy_out` | Output directory for metrics JSON and heatmap video |
| `--no-video` | `false` | Skip generating the fluency heatmap video |
| `--trim-silence` | `false` | Auto-trim leading/trailing silence before analysis |

---

## Output

```
========================================================
  SpeakEasy Report — Local Speech Fluency Coach
========================================================

  File:            presentation.mp4
  Duration:        3m 42s
  Words:           445 (120 wpm)

  Fluency Score:   87.4% (up from previous session) ✅
    - 389 fluent words (87.4%)
    - 56 disfluent words (12.6%)

  Filler Words:    18 (4.9 per minute)
    - "um": 12
    - "uh": 4
    - "like": 2

  Longest Fluent Streak:  47 words
  Speaking Rate Variance: 0.21s (slight unevenness)

  Trend: Improving

  Heatmap Video:   ./speakeasy_out/presentation_fluency_heatmap.mp4

  Disclaimer: This is a coaching tool, not a clinical diagnosis.
  SpeakEasy runs entirely offline. No data leaves your machine.
========================================================
```

Metrics are also saved as JSON in the output directory.

---

## How It Works

1. **Extract audio** — ffmpeg converts input to 16kHz mono WAV
2. **Transcribe** — Whisper transcribes with `--word_timestamps True`, producing per-word confidence scores
3. **Analyze** — numpy computes filler frequency, fluent streaks, gap variance, and regression across sessions
4. **Visualize** — build\_ass\_fluency.py generates color-coded ASS subtitles; ffmpeg burns them into a heatmap video

### Confidence → Color Mapping

| Confidence | Color | Interpretation |
|------------|-------|----------------|
| ≥ 0.95 | Green | Fluent |
| 0.80–0.94 | Yellow | Mild uncertainty |
| 0.50–0.79 | Orange | Likely disfluent |
| < 0.50 | Red | Severe disfluency |
| any (filler word) | Magenta | Known filler ("um", "uh", "like", …) |

---

## Tech Stack

| Component | Role |
|-----------|------|
| [openai-whisper](https://github.com/openai/whisper) | Transcription + per-word confidence scores |
| numpy | Statistical analysis, linear regression |
| ffmpeg | Audio extraction, silence trimming, video encoding |

---

## Touchups Needed

This is a weekend prototype. The core hack works, but the following areas need attention before it's production-ready:

- **Error handling** — edge cases (empty audio, whisper model download failures, corrupt input files) need graceful recovery
- **Confidence normalization** — raw confidence varies across recordings due to background noise, mic quality, and accent. A within-recording z-score normalization would make thresholds more reliable
- **Accent baseline** — non-native speakers get systematically lower confidence. A per-recording mean offset would reduce false positives
- **Filler word list** — the current set is hardcoded. Should be user-configurable via a config file
- **Multiple languages** — currently English-only (`--language en`). Support other Whisper languages
- **Tests** — no test suite exists. Needs unit tests for analysis logic and integration tests for the full pipeline
- **Performance** — Whisper `base.en` is slow on CPU. Add model caching, optional GPU support docs
- **CLI polish** — progress bars, colored terminal output, `--version` flag
- **Disfluency type classification** — currently just flags "low_confidence" vs "filler". Could use confidence dip patterns to distinguish stutter types (repetition vs. prolongation vs. block)
- **Audio pre-processing** — noise reduction, normalization, better silence detection
- **Web interface** — a local HTML/JS GUI would make this accessible to non-technical users
- **Batch processing** — process multiple files in one run for power users

---

## License

MIT
