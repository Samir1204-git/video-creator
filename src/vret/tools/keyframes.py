"""Extract I-frame keyframes via ffmpeg."""
import subprocess
from pathlib import Path


def run(video_path, cfg, out_dir, logger, fresh=True):
    logger.info("=== Stage: keyframes ===")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fmt = cfg["extraction"]["frame_format"]

    existing = sorted(out_dir.glob(f"key_*.{fmt}"))
    if not fresh and existing:
        logger.info(f"resume: {len(existing)} keyframes present, skipping")
        return {"count": len(existing), "dir": str(out_dir), "resumed": True}
    if fresh:
        for f in existing:
            f.unlink()

    pattern = str(out_dir / f"key_%03d.{fmt}")
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vf", "select='eq(pict_type,I)'",
        "-vsync", "vfr",
        "-q:v", "3",
        pattern,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            logger.warning(f"keyframe extraction warn: {r.stderr[-300:]}")
    except Exception as e:
        logger.error(f"keyframes error: {e}")
        return {"error": str(e)}

    keys = sorted(out_dir.glob(f"key_*.{fmt}"))
    logger.info(f"extracted {len(keys)} keyframes -> {out_dir}")
    return {"count": len(keys), "dir": str(out_dir)}
