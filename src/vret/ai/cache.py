"""SHA256-keyed local cache for Gemini responses (0 repeat cost)."""
import hashlib
import json
from pathlib import Path


class ResponseCache:
    def __init__(self, cache_dir):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def hash_image(image_bytes, prompt_id):
        h = hashlib.sha256()
        h.update(prompt_id.encode("utf-8"))
        h.update(b"::")
        h.update(image_bytes)
        return h.hexdigest()

    @staticmethod
    def hash_text(text, prompt_id):
        h = hashlib.sha256()
        h.update(prompt_id.encode("utf-8"))
        h.update(b"::")
        h.update(text.encode("utf-8"))
        return h.hexdigest()

    def get(self, key):
        p = self.cache_dir / f"{key}.json"
        if p.exists():
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return None
        return None

    def set(self, key, value):
        p = self.cache_dir / f"{key}.json"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
