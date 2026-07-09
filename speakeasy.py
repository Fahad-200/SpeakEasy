#!/usr/bin/env python3
"""SpeakEasy — Local Speech Fluency Coach.

Uses Whisper's per-word confidence scores as a disfluency detector.
No cloud, no ML training, no data leaves your machine.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile

from scripts.analyze_fluency import analyze, load_whisper_json
from scripts.build_ass_fluency import build_ass
from scripts.report import print_report
from scripts.save_history import add_session

WHISPER_MODELS = ["tiny.en", "base.en", "small.en", "medium.en", "large"]


def extract_audio(input_path, output_path):
    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-vn", "-ac", "1", "-ar", "16000",
        "-sample_fmt", "s16",
        output_path,
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return output_path


def auto_trim_silence(audio_path):
    trimmed_path = audio_path.replace(".wav", "_trimmed.wav")
    cmd = [
        "ffmpeg", "-y", "-i", audio_path,
        "-af", "silenceremove=start_periods=1:start_duration=0.5:start_threshold=-50dB:"
              "detection=peak,aformat=dblp,areverse,silenceremove=start_periods=1:"
              "start_duration=0.5:start_threshold=-50dB:detection=peak,aformat=dblp,areverse",
        trimmed_path,
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return trimmed_path


def transcribe(audio_path, model_name):
    import whisper
    model = whisper.load_model(model_name)
    result = model.transcribe(audio_path, word_timestamps=True, language="en")
    return result


def build_fluency_heatmap(input_path, ass_path, output_path):
    ass_escaped = ass_path.replace("\\", "/").replace(":", "\\\\:")
    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-vf", f"ass={ass_escaped}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        output_path,
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="SpeakEasy — Local Speech Fluency Coach",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  speakeasy.py recording.mp4\n"
            "  speakeasy.py --model small.en --output-dir ./results speech.wav\n"
        ),
    )
    parser.add_argument("input", help="Input audio or video file")
    parser.add_argument(
        "--model", default="base.en", choices=WHISPER_MODELS,
        help="Whisper model size (default: base.en)",
    )
    parser.add_argument(
        "--output-dir", default=None,
        help="Output directory (default: ./speakeasy_out)",
    )
    parser.add_argument(
        "--no-video", action="store_true",
        help="Skip generating the fluency heatmap video",
    )
    parser.add_argument(
        "--trim-silence", action="store_true",
        help="Auto-trim leading/trailing silence before analysis",
    )

    args = parser.parse_args()

    input_path = os.path.abspath(args.input)
    if not os.path.exists(input_path):
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    output_dir = args.output_dir or os.path.join(os.getcwd(), "speakeasy_out")
    os.makedirs(output_dir, exist_ok=True)

    basename = os.path.splitext(os.path.basename(input_path))[0]

    with tempfile.TemporaryDirectory(prefix="speakeasy_") as workdir:
        audio_path = os.path.join(workdir, "audio.wav")

        print(f"Extracting audio from {input_path}...")
        extract_audio(input_path, audio_path)

        if args.trim_silence:
            print("Trimming silence...")
            try:
                audio_path = auto_trim_silence(audio_path)
            except subprocess.CalledProcessError:
                print("Warning: silence trimming failed, using original audio")

        print(f"Transcribing with whisper ({args.model})...")
        result = transcribe(audio_path, args.model)

        transcript_path = os.path.join(workdir, "transcript.json")
        with open(transcript_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        print("Analyzing fluency...")
        words = load_whisper_json(transcript_path)
        metrics = analyze(words)

        print("Saving to session history...")
        history = add_session(input_path, metrics)
        trend_label = history.get("trend_label", "")

        metrics_path = os.path.join(output_dir, f"{basename}_metrics.json")
        with open(metrics_path, "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2)

        output_video = None
        if not args.no_video and metrics["total_words"] > 0:
            print("Building fluency heatmap video...")
            ass_path = os.path.join(workdir, "captions.ass")
            build_ass(transcript_path, ass_path)
            output_video = os.path.join(output_dir, f"{basename}_fluency_heatmap.mp4")
            try:
                build_fluency_heatmap(input_path, ass_path, output_video)
            except subprocess.CalledProcessError as e:
                print(f"Warning: heatmap video generation failed (non-critical): {e}")
                output_video = None

        print_report(metrics, trend_label, os.path.basename(input_path), output_video)


if __name__ == "__main__":
    main()
