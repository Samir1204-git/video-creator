"""Face analysis via Gemini Vision — per scene representative frame."""
import json
from pathlib import Path

from ..ai.gemini_client import GeminiClient
from ..ai.prompt_library import FACE_ANALYSIS, PROMPT_IDS


def run(scenes, cfg, out_path, logger, client=None):
    logger.info("=== Stage: face_analysis (Gemini Vision) ===")
    if not scenes:
        logger.warning("no scenes — skipping face_analysis")
        return {"per_scene": [], "note": "no_scenes"}

    if client is None:
        try:
            client = GeminiClient(cfg, logger=logger)
        except FileNotFoundError as e:
            logger.error(f"gemini key missing: {e}")
            out = {"per_scene": [], "error": str(e)}
            Path(out_path).parent.mkdir(parents=True, exist_ok=True)
            Path(out_path).write_text(json.dumps(out, indent=2))
            return out

    per_scene = []
    for sc in scenes:
        img_path = sc.get("representative_path")
        if not img_path or not Path(img_path).exists():
            logger.warning(f"scene {sc['scene_id']}: rep image missing")
            continue
        try:
            res = client.analyze_image(img_path, FACE_ANALYSIS, PROMPT_IDS["face"])
            per_scene.append({
                "scene_id": sc["scene_id"],
                "start_sec": sc["start_sec"],
                "end_sec": sc["end_sec"],
                "cached": res.get("cached", False),
                "analysis": res.get("parsed", {}),
            })
        except Exception as e:
            logger.error(f"face scene {sc['scene_id']} failed: {e}")
            per_scene.append({
                "scene_id": sc["scene_id"],
                "error": str(e),
            })

    # Aggregate summary
    total_faces = 0
    scenes_with_faces = 0
    for s in per_scene:
        a = s.get("analysis") or {}
        fc = a.get("face_count", 0) if isinstance(a, dict) else 0
        if isinstance(fc, int) and fc > 0:
            scenes_with_faces += 1
            total_faces += fc

    result = {
        "per_scene": per_scene,
        "summary": {
            "scenes_analyzed": len(per_scene),
            "scenes_with_faces": scenes_with_faces,
            "total_face_detections": total_faces,
        },
        "budget": client.budget.summary(),
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(result, indent=2, ensure_ascii=False))
    logger.info(f"face_analysis: {scenes_with_faces}/{len(per_scene)} scenes have faces")
    return result
