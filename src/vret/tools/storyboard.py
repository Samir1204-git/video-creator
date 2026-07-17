"""Storyboard contact sheet from scene representative frames."""
import json
import math
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_OK = True
except ImportError:
    PIL_OK = False


def run(scenes, out_dir, logger, cols=4, thumb_w=320):
    logger.info("=== Stage: storyboard ===")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if not PIL_OK:
        logger.warning("PIL not installed — storyboard skipped")
        return {"error": "pil_missing"}
    if not scenes:
        return {"error": "no_scenes"}

    thumbs = []
    for sc in scenes:
        p = sc.get("representative_path")
        if not p or not Path(p).exists():
            continue
        try:
            im = Image.open(p).convert("RGB")
            ratio = thumb_w / im.width
            im = im.resize((thumb_w, int(im.height * ratio)))
            thumbs.append((sc, im))
        except Exception as e:
            logger.warning(f"thumb {p} failed: {e}")

    if not thumbs:
        return {"error": "no_thumbs"}

    thumb_h = thumbs[0][1].height
    rows = math.ceil(len(thumbs) / cols)
    label_h = 24
    W = thumb_w * cols
    H = (thumb_h + label_h) * rows
    canvas = Image.new("RGB", (W, H), (18, 18, 22))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None

    for i, (sc, im) in enumerate(thumbs):
        r, c = i // cols, i % cols
        x = c * thumb_w
        y = r * (thumb_h + label_h)
        canvas.paste(im, (x, y))
        label = f"S{sc['scene_id']:02d}  {sc['start_sec']:.1f}s-{sc['end_sec']:.1f}s"
        draw.rectangle([x, y + thumb_h, x + thumb_w, y + thumb_h + label_h],
                       fill=(30, 30, 36))
        draw.text((x + 6, y + thumb_h + 5), label, fill=(220, 220, 220), font=font)

    out_path = out_dir / "storyboard.jpg"
    canvas.save(out_path, quality=88)
    logger.info(f"storyboard saved: {out_path} ({len(thumbs)} tiles)")
    return {"path": str(out_path), "tiles": len(thumbs)}
