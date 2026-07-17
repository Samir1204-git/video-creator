#!/usr/bin/env python3
"""VRET v0.5.0 — one-command entrypoint.

Usage:
    python3 run.py path/to/source.mp4
    python3 run.py path/to/source.mp4 --output ~/vret_out --no-fresh
    python3 run.py path/to/source.mp4 --skip-ai
"""
import argparse
import json
import sys
from pathlib import Path

# Allow direct execution without pip install
HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
if SRC.exists() and str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from vret.pipeline import run_pipeline
from vret import __version__, __edition__


def main():
    ap = argparse.ArgumentParser(
        description=f"VRET v{__version__} ({__edition__}) — "
                    "Video Reverse Engineering Toolkit"
    )
    ap.add_argument("video", help="Path to source video file")
    ap.add_argument("--output", "-o", default=".",
                    help="Output base directory (default: current dir)")
    ap.add_argument("--no-fresh", action="store_true",
                    help="Resume mode: reuse existing frames/keyframes if present")
    ap.add_argument("--config", default=None, help="Path to defaults.json override")
    ap.add_argument("--skip-ai", action="store_true",
                    help="Skip Gemini Vision calls (face/character/environment)")
    ap.add_argument("--skip-audio", action="store_true",
                    help="Skip audio mood analysis")
    ap.add_argument("--version", action="version",
                    version=f"VRET v{__version__} ({__edition__})")
    args = ap.parse_args()

    video = Path(args.video).expanduser().resolve()
    if not video.exists():
        print(f"ERROR: video not found: {video}", file=sys.stderr)
        sys.exit(2)

    results = run_pipeline(
        video_path=str(video),
        output_root=args.output,
        fresh=not args.no_fresh,
        config_path=args.config,
        skip_ai=args.skip_ai,
        skip_audio=args.skip_audio,
    )

    # Print short summary
    print("\n" + "=" * 60)
    print(f"VRET v{__version__} — DONE")
    print("=" * 60)
    mp = results.get("master_prompt", {}) or {}
    print(f"Scenes detected      : {results.get('scenes', {}).get('scene_count', '?')}")
    print(f"Frames extracted     : {results.get('frames', {}).get('count', '?')}")
    print(f"Master prompt        : {mp.get('recommended_model', 'n/a')} recommended")
    if results.get("gemini_budget"):
        print(f"Gemini API calls     : {results['gemini_budget'].get('total_calls', 0)}")
    rep = results.get("report", {}) or {}
    print(f"Report               : {rep.get('report_path', 'n/a')}")
    print("=" * 60)


if __name__ == "__main__":
    main()
