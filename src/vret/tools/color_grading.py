"""Color grading & palette extraction — LOCAL, no API.

Uses K-means on sampled frames to extract dominant colors + infer grading style.
"""
import json
from pathlib import Path

try:
    import cv2
    import numpy as np
    CV_OK = True
except ImportError:
    CV_OK = False

try:
    from sklearn.cluster import KMeans
    SKLEARN_OK = True
except ImportError:
    SKLEARN_OK = False


def _rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def _color_name(rgb):
    r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
    if max(r, g, b) < 40:
        return "black"
    if min(r, g, b) > 220:
        return "white"
    if abs(r - g) < 15 and abs(g - b) < 15:
        if r > 160:
            return "light_gray"
        return "gray" if r > 80 else "dark_gray"
    if r > g and r > b:
        if g > 130 and b < 100:
            return "orange"
        return "warm_red"
    if g > r and g > b:
        return "green"
    if b > r and b > g:
        return "cool_blue"
    if r > 150 and g > 100 and b < 100:
        return "amber"
    if r > 150 and b > 150 and g < 100:
        return "magenta"
    return "mixed"


def _infer_grading(dom_colors, avg_saturation, avg_brightness):
    warm = sum(1 for c in dom_colors if c in ("warm_red", "orange", "amber"))
    cool = sum(1 for c in dom_colors if c in ("cool_blue",))
    if warm >= 2 and cool >= 1:
        return "teal_and_orange"
    if warm >= 2:
        return "warm_golden_hour"
    if cool >= 2:
        return "cool_desaturated"
    if avg_saturation < 40:
        return "muted_desaturated"
    if avg_brightness < 60:
        return "low_key_dark"
    if avg_brightness > 180:
        return "high_key_bright"
    return "natural_neutral"


def run(frames_dir, cfg, out_path, logger):
    logger.info("=== Stage: color_grading (local K-means) ===")
    if not CV_OK:
        out = {"error": "opencv_missing"}
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(out, indent=2))
        return out

    frames = sorted(Path(frames_dir).glob("frame_*.jpg"))
    if not frames:
        return {"error": "no_frames"}

    n_sample = cfg["color_grading"]["sample_frames"]
    k = cfg["color_grading"]["palette_size"]
    step = max(1, len(frames) // n_sample)
    sampled = frames[::step][:n_sample]

    all_pixels = []
    brightness_vals = []
    saturation_vals = []
    for fp in sampled:
        img = cv2.imread(str(fp))
        if img is None:
            continue
        # Resize small for speed
        img_small = cv2.resize(img, (80, 45))
        rgb = cv2.cvtColor(img_small, cv2.COLOR_BGR2RGB).reshape(-1, 3)
        all_pixels.append(rgb)
        hsv = cv2.cvtColor(img_small, cv2.COLOR_BGR2HSV)
        brightness_vals.append(float(hsv[..., 2].mean()))
        saturation_vals.append(float(hsv[..., 1].mean()))

    if not all_pixels:
        return {"error": "no_readable_frames"}

    pixels = np.vstack(all_pixels).astype(np.float32)

    if SKLEARN_OK:
        km = KMeans(n_clusters=k, n_init=3, random_state=42).fit(pixels)
        centers = km.cluster_centers_
        labels = km.labels_
        counts = np.bincount(labels, minlength=k)
    else:
        # Fallback: cv2 kmeans
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(
            pixels, k, None, criteria, 3, cv2.KMEANS_RANDOM_CENTERS
        )
        labels = labels.flatten()
        counts = np.bincount(labels, minlength=k)

    order = np.argsort(-counts)
    palette = []
    for i in order:
        c = centers[i]
        palette.append({
            "rgb": [int(c[0]), int(c[1]), int(c[2])],
            "hex": _rgb_to_hex(c),
            "name": _color_name(c),
            "share_pct": round(float(counts[i]) / float(counts.sum()) * 100, 2),
        })

    dom_names = [p["name"] for p in palette[:4]]
    avg_bright = round(float(np.mean(brightness_vals)), 2) if brightness_vals else 0
    avg_sat = round(float(np.mean(saturation_vals)), 2) if saturation_vals else 0
    grading = _infer_grading(dom_names, avg_sat, avg_bright)

    result = {
        "palette": palette,
        "dominant_names": dom_names,
        "avg_brightness_0_255": avg_bright,
        "avg_saturation_0_255": avg_sat,
        "inferred_grading_style": grading,
        "sampled_frames": len(sampled),
        "cluster_count": k,
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(result, indent=2))
    logger.info(f"color_grading: style={grading}, dominant={dom_names[:3]}")
    return result
