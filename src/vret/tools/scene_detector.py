"""Histogram-based scene detection on sampled frames."""
import json
from pathlib import Path

try:
    import cv2
    import numpy as np
    CV_OK = True
except ImportError:
    CV_OK = False


def _hist(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1], None, [50, 60], [0, 180, 0, 256])
    cv2.normalize(h, h)
    return h.flatten()


def run(frames_dir, cfg, out_path, logger):
    logger.info("=== Stage: scene_detector ===")
    if not CV_OK:
        logger.warning("OpenCV not installed — scene detection skipped")
        out = {"scenes": [], "note": "opencv_missing"}
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(out, indent=2))
        return out

    frames = sorted(Path(frames_dir).glob("frame_*.jpg"))
    if not frames:
        logger.warning("no frames found for scene detection")
        return {"scenes": []}

    threshold = cfg["scene_detection"]["threshold"]
    min_len = cfg["scene_detection"]["min_scene_length_sec"]
    fps = cfg["extraction"]["fps"]

    prev_hist = None
    boundaries = [0]
    diffs = []
    for i, fp in enumerate(frames):
        img = cv2.imread(str(fp))
        if img is None:
            continue
        h = _hist(img)
        if prev_hist is not None:
            d = cv2.compareHist(prev_hist, h, cv2.HISTCMP_BHATTACHARYYA)
            diffs.append(d)
            if d > threshold:
                # enforce min length
                if (i - boundaries[-1]) / fps >= min_len:
                    boundaries.append(i)
        prev_hist = h

    boundaries.append(len(frames) - 1)
    scenes = []
    for k in range(len(boundaries) - 1):
        start_idx = boundaries[k]
        end_idx = boundaries[k + 1]
        rep_idx = (start_idx + end_idx) // 2
        scenes.append({
            "scene_id": k,
            "start_frame": start_idx,
            "end_frame": end_idx,
            "start_sec": round(start_idx / fps, 2),
            "end_sec": round(end_idx / fps, 2),
            "representative_frame": frames[rep_idx].name,
            "representative_path": str(frames[rep_idx]),
            "duration_sec": round((end_idx - start_idx) / fps, 2),
        })

    result = {
        "scene_count": len(scenes),
        "threshold": threshold,
        "scenes": scenes,
        "diff_stats": {
            "max": round(float(np.max(diffs)), 4) if diffs else 0,
            "mean": round(float(np.mean(diffs)), 4) if diffs else 0,
        },
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(result, indent=2))
    logger.info(f"detected {len(scenes)} scenes")
    return result
