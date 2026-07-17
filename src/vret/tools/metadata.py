"""Extract video metadata via ffprobe."""
import json
import subprocess
from pathlib import Path


def run(video_path, cfg, out_dir, logger):
    logger.info("=== Stage: metadata ===")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    full_path = out_dir / "source_metadata.json"
    summary_path = out_dir / "source_metadata_summary.json"

    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "quiet", "-print_format", "json",
                "-show_format", "-show_streams", str(video_path),
            ],
            capture_output=True, text=True, timeout=60,
        )
        if r.returncode != 0:
            logger.error(f"ffprobe failed: {r.stderr}")
            return {"error": r.stderr}
        data = json.loads(r.stdout)
    except Exception as e:
        logger.error(f"metadata extraction error: {e}")
        return {"error": str(e)}

    with open(full_path, "w") as f:
        json.dump(data, f, indent=2)

    # Summary
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    fmt = data.get("format", {})

    def _fps(rate_str):
        try:
            num, den = rate_str.split("/")
            return round(int(num) / int(den), 3)
        except Exception:
            return None

    summary = {
        "duration_sec": float(fmt.get("duration", 0)) if fmt.get("duration") else None,
        "size_bytes": int(fmt.get("size", 0)) if fmt.get("size") else None,
        "bit_rate": int(fmt.get("bit_rate", 0)) if fmt.get("bit_rate") else None,
        "format_name": fmt.get("format_name"),
        "video": {
            "codec": vstream.get("codec_name"),
            "width": vstream.get("width"),
            "height": vstream.get("height"),
            "fps": _fps(vstream.get("avg_frame_rate", "0/1")),
            "pix_fmt": vstream.get("pix_fmt"),
        } if vstream else None,
        "audio": {
            "codec": astream.get("codec_name"),
            "sample_rate": astream.get("sample_rate"),
            "channels": astream.get("channels"),
        } if astream else None,
    }
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    logger.info(f"metadata: {summary['video']['width']}x{summary['video']['height']} "
                f"@ {summary['video']['fps']}fps, {summary['duration_sec']}s")
    return summary
