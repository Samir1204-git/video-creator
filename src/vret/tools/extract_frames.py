"""Extract sampled frames at N FPS."""
import subprocess
from pathlib import Path


def run(video_path, cfg, out_dir, logger, fresh=True):
    logger.info("=== Stage: extract_frames ===")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = cfg["extraction"]["fps"]
    fmt = cfg["extraction"]["frame_format"]
    quality = cfg["extraction"].get("frame_quality", 3)

    existing = sorted(out_dir.glob(f"frame_*.{fmt}"))
    if not fresh and existing:
        logger.info(f"resume: {len(existing)} frames already present, skipping extraction")
        return {"count": len(existing), "dir": str(out_dir), "resumed": True}

    # fresh: clear old frames
    if fresh:
        for f in existing:
            f.unlink()

    pattern = str(out_dir / f"frame_%04d.{fmt}")
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vf", f"fps={fps}",
        "-q:v", str(quality),
        pattern,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            logger.error(f"ffmpeg frame extract failed: {r.stderr[-400:]}")
            return {"error": r.stderr[-400:]}
    except Exception as e:
        logger.error(f"extract_frames error: {e}")
        return {"error": str(e)}

    frames = sorted(out_dir.glob(f"frame_*.{fmt}"))
    logger.info(f"extracted {len(frames)} frames @ {fps}fps -> {out_dir}")
    return {"count": len(frames), "dir": str(out_dir), "fps": fps}
