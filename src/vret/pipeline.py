"""VRET v0.5.0 pipeline orchestrator."""
import json
from pathlib import Path

from .config import load_config, get_output_path
from .logger import setup_logger
from .tools import (
    verify, metadata, extract_frames, keyframes, scene_detector,
    face_analysis, character_analysis, environment_analysis,
    color_grading, audio_mood, master_prompt as master_prompt_mod,
    storyboard, report,
)
from .ai.gemini_client import GeminiClient


def run_pipeline(video_path, output_root=None, fresh=True, config_path=None,
                 skip_ai=False, skip_audio=False):
    cfg = load_config(config_path)
    base = Path(output_root or ".").resolve()
    (base / "output").mkdir(parents=True, exist_ok=True)
    log_dir = base / cfg["output_dirs"]["logs"]
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = setup_logger(log_file=str(log_dir / "vret.log"))

    logger.info(f"VRET v0.5.0 pipeline start — video={video_path}, fresh={fresh}")

    results = {}

    # 1. Verify
    results["verify"] = verify.run(video_path, cfg, logger)
    if not results["verify"]["video_exists"]:
        logger.error("aborting: video not found")
        return results
    if not results["verify"]["ffmpeg"]["found"]:
        logger.error("aborting: ffmpeg not installed")
        return results

    # 2. Metadata
    md_dir = get_output_path(cfg, "metadata", base)
    results["metadata"] = metadata.run(video_path, cfg, md_dir, logger)

    # 3. Frames
    fr_dir = get_output_path(cfg, "frames", base)
    results["frames"] = extract_frames.run(video_path, cfg, fr_dir, logger, fresh=fresh)

    # 4. Keyframes
    kf_dir = get_output_path(cfg, "keyframes", base)
    results["keyframes"] = keyframes.run(video_path, cfg, kf_dir, logger, fresh=fresh)

    # 5. Scenes
    an_dir = get_output_path(cfg, "analysis", base)
    results["scenes"] = scene_detector.run(fr_dir, cfg, an_dir / "scenes.json", logger)
    scenes = results["scenes"].get("scenes", [])

    # 6. Color grading (local)
    results["color_grading"] = color_grading.run(fr_dir, cfg, an_dir / "color_grading.json", logger)

    # 7. Audio mood
    if not skip_audio:
        results["audio_mood"] = audio_mood.run(
            video_path, cfg, md_dir, an_dir / "audio_mood.json", logger
        )
    else:
        results["audio_mood"] = {"skipped": True}

    # 8-10. AI vision (Gemini)
    gemini_client = None
    if not skip_ai:
        try:
            gemini_client = GeminiClient(cfg, logger=logger)
        except FileNotFoundError as e:
            logger.warning(f"AI stages skipped — {e}")
            skip_ai = True

    if not skip_ai and scenes:
        results["faces"] = face_analysis.run(
            scenes, cfg, an_dir / "face_analysis.json", logger, client=gemini_client
        )
        results["characters"] = character_analysis.run(
            scenes, cfg, an_dir / "character_analysis.json", logger, client=gemini_client
        )
        results["environment"] = environment_analysis.run(
            scenes, cfg, an_dir / "environment_analysis.json", logger, client=gemini_client
        )
        results["gemini_budget"] = gemini_client.budget.summary()
    else:
        results["faces"] = {"skipped": True}
        results["characters"] = {"skipped": True}
        results["environment"] = {"skipped": True}
        results["gemini_budget"] = None

    # 11. Storyboard
    sb_dir = get_output_path(cfg, "storyboard", base)
    results["storyboard"] = storyboard.run(scenes, sb_dir, logger)

    # 12. Master prompt
    pr_dir = get_output_path(cfg, "prompts", base)
    results["master_prompt"] = master_prompt_mod.run(
        results, cfg, pr_dir, logger, client=gemini_client
    )

    # 13. Report
    rp_dir = get_output_path(cfg, "reports", base)
    results["report"] = report.run(results, cfg, rp_dir, logger)

    logger.info("VRET v0.5.0 pipeline complete ✓")
    return results
