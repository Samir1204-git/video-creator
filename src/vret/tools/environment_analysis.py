"""Environment / scene description via Gemini Vision."""
import json
from collections import Counter
from pathlib import Path

from ..ai.gemini_client import GeminiClient
from ..ai.prompt_library import ENVIRONMENT_ANALYSIS, PROMPT_IDS


def run(scenes, cfg, out_path, logger, client=None):
    logger.info("=== Stage: environment_analysis (Gemini Vision) ===")
    if not scenes:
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
            continue
        try:
            res = client.analyze_image(img_path, ENVIRONMENT_ANALYSIS, PROMPT_IDS["environment"])
            per_scene.append({
                "scene_id": sc["scene_id"],
                "start_sec": sc["start_sec"],
                "end_sec": sc["end_sec"],
                "cached": res.get("cached", False),
                "analysis": res.get("parsed", {}),
            })
        except Exception as e:
            logger.error(f"env scene {sc['scene_id']} failed: {e}")
            per_scene.append({"scene_id": sc["scene_id"], "error": str(e)})

    loc_types = Counter()
    moods = Counter()
    lighting = Counter()
    for s in per_scene:
        a = s.get("analysis") or {}
        if not isinstance(a, dict):
            continue
        if a.get("location_type"):
            loc_types[a["location_type"]] += 1
        if a.get("mood"):
            moods[a["mood"]] += 1
        if a.get("lighting_style"):
            lighting[a["lighting_style"]] += 1

    result = {
        "per_scene": per_scene,
        "summary": {
            "scenes_analyzed": len(per_scene),
            "location_distribution": dict(loc_types),
            "mood_distribution": dict(moods),
            "lighting_distribution": dict(lighting),
            "dominant_mood": moods.most_common(1)[0][0] if moods else None,
            "dominant_location": loc_types.most_common(1)[0][0] if loc_types else None,
        },
        "budget": client.budget.summary(),
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(result, indent=2, ensure_ascii=False))
    logger.info(f"environment_analysis: {len(per_scene)} scenes, "
                f"dominant mood={result['summary']['dominant_mood']}")
    return result
