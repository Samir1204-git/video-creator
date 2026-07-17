"""Character + wardrobe analysis via Gemini Vision."""
import json
from pathlib import Path

from ..ai.gemini_client import GeminiClient
from ..ai.prompt_library import CHARACTER_ANALYSIS, PROMPT_IDS


def run(scenes, cfg, out_path, logger, client=None):
    logger.info("=== Stage: character_analysis (Gemini Vision) ===")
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
            res = client.analyze_image(img_path, CHARACTER_ANALYSIS, PROMPT_IDS["character"])
            per_scene.append({
                "scene_id": sc["scene_id"],
                "start_sec": sc["start_sec"],
                "end_sec": sc["end_sec"],
                "cached": res.get("cached", False),
                "analysis": res.get("parsed", {}),
            })
        except Exception as e:
            logger.error(f"character scene {sc['scene_id']} failed: {e}")
            per_scene.append({"scene_id": sc["scene_id"], "error": str(e)})

    # Aggregate wardrobe palette + character continuity
    palettes = []
    char_counts = []
    for s in per_scene:
        a = s.get("analysis") or {}
        if isinstance(a, dict):
            wp = a.get("wardrobe_palette")
            if wp:
                palettes.append(wp)
            cc = a.get("character_count")
            if isinstance(cc, int):
                char_counts.append(cc)

    result = {
        "per_scene": per_scene,
        "summary": {
            "scenes_analyzed": len(per_scene),
            "avg_characters_per_scene": (
                round(sum(char_counts) / len(char_counts), 2) if char_counts else 0
            ),
            "wardrobe_palettes_observed": palettes[:10],
        },
        "budget": client.budget.summary(),
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(result, indent=2, ensure_ascii=False))
    logger.info(f"character_analysis: {len(per_scene)} scenes analyzed")
    return result
