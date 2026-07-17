"""Verify system dependencies (ffmpeg, ffprobe, python libs)."""
import shutil
import subprocess
from pathlib import Path


def check_binary(name):
    p = shutil.which(name)
    if not p:
        return {"name": name, "found": False, "path": None, "version": None}
    try:
        out = subprocess.run(
            [name, "-version"], capture_output=True, text=True, timeout=10
        )
        first = (out.stdout or out.stderr).splitlines()[0] if (out.stdout or out.stderr) else ""
    except Exception:
        first = ""
    return {"name": name, "found": True, "path": p, "version": first}


def check_python_lib(name):
    try:
        __import__(name)
        return {"name": name, "found": True}
    except ImportError:
        return {"name": name, "found": False}


def run(video_path, cfg, logger):
    logger.info("=== Stage: verify ===")
    report = {
        "video_exists": Path(video_path).exists(),
        "video_size_bytes": Path(video_path).stat().st_size if Path(video_path).exists() else 0,
        "ffmpeg": check_binary("ffmpeg"),
        "ffprobe": check_binary("ffprobe"),
        "libs": {
            "cv2": check_python_lib("cv2"),
            "numpy": check_python_lib("numpy"),
            "PIL": check_python_lib("PIL"),
            "requests": check_python_lib("requests"),
            "librosa": check_python_lib("librosa"),
            "sklearn": check_python_lib("sklearn"),
        },
        "gemini_key_present": Path(cfg["gemini"]["key_path"]).exists(),
    }
    if not report["video_exists"]:
        logger.error(f"Video not found: {video_path}")
    if not report["ffmpeg"]["found"]:
        logger.warning("ffmpeg not found — install with: pkg install ffmpeg")
    if not report["gemini_key_present"]:
        logger.warning(
            f"Gemini key not found at {cfg['gemini']['key_path']} — "
            "AI stages will be skipped."
        )
    return report
