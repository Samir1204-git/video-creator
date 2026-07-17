"""Configuration loader for VRET v0.5.0."""
import json
import os
from pathlib import Path


def load_config(config_path=None):
    """Load defaults.json config, allow user overrides."""
    if config_path is None:
        here = Path(__file__).resolve().parent.parent.parent
        config_path = here / "config" / "defaults.json"
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    # Expand ~ in gemini.key_path
    if "gemini" in cfg and "key_path" in cfg["gemini"]:
        cfg["gemini"]["key_path"] = os.path.expanduser(cfg["gemini"]["key_path"])
    return cfg


def get_output_path(cfg, key, base_dir="."):
    """Resolve output path relative to base_dir."""
    rel = cfg["output_dirs"].get(key, f"output/{key}")
    p = Path(base_dir) / rel
    p.mkdir(parents=True, exist_ok=True)
    return p
