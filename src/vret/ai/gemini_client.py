"""Gemini 2.0 Flash Vision client — Termux/Android friendly.

Uses only `requests` (no heavy SDK). Handles image + text via base64.
"""
import base64
import json
import os
from pathlib import Path

import requests

from .cache import ResponseCache
from .budget import BudgetTracker
from .retry import with_retry


class GeminiClient:
    def __init__(self, cfg, logger=None):
        self.cfg = cfg["gemini"]
        self.model = self.cfg["model"]
        self.endpoint = self.cfg["endpoint"]
        self.timeout = self.cfg.get("timeout_sec", 60)
        self.max_retries = self.cfg.get("max_retries", 3)
        self.logger = logger
        self.api_key = self._load_key()

        self.cache = ResponseCache(self.cfg["cache_dir"])
        self.budget = BudgetTracker(
            rate_per_min=self.cfg.get("rate_limit_per_min", 15),
            daily_cap=self.cfg.get("daily_limit", 1500),
            usd_cap=cfg.get("analysis", {}).get("budget_usd", 1.0),
            free_tier=cfg.get("analysis", {}).get("gemini_flash_free", True),
            logger=logger,
        )

    def _load_key(self):
        key_path = Path(self.cfg["key_path"])
        env_key = os.environ.get("GEMINI_API_KEY")
        if env_key:
            return env_key.strip()
        if key_path.exists():
            return key_path.read_text().strip()
        raise FileNotFoundError(
            f"Gemini API key not found at {key_path} and GEMINI_API_KEY env var not set. "
            "Create it with: mkdir -p ~/.vret && echo YOUR_KEY > ~/.vret/gemini.key"
        )

    def _url(self):
        return f"{self.endpoint}/{self.model}:generateContent?key={self.api_key}"

    def analyze_image(self, image_path, system_prompt, prompt_id):
        """
        Send image + prompt to Gemini Vision. Returns parsed dict.
        Cache-checked before API call. Returns dict with 'raw' + 'parsed' + 'cached' fields.
        """
        image_path = Path(image_path)
        image_bytes = image_path.read_bytes()
        cache_key = self.cache.hash_image(image_bytes, prompt_id)

        cached = self.cache.get(cache_key)
        if cached is not None:
            if self.logger:
                self.logger.info(f"[cache-hit] {image_path.name} ({prompt_id})")
            cached["cached"] = True
            return cached

        self.budget.check_budget()
        self.budget.wait_slot()

        b64 = base64.b64encode(image_bytes).decode("utf-8")
        mime = "image/jpeg" if image_path.suffix.lower() in [".jpg", ".jpeg"] else "image/png"

        payload = {
            "contents": [{
                "parts": [
                    {"text": system_prompt},
                    {"inline_data": {"mime_type": mime, "data": b64}},
                ]
            }],
            "generationConfig": {
                "temperature": 0.2,
                "topP": 0.9,
                "maxOutputTokens": 1024,
                "responseMimeType": "application/json",
            },
        }

        def _call():
            r = requests.post(
                self._url(),
                json=payload,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"},
            )
            if r.status_code == 429:
                raise RuntimeError(f"429 rate-limit: {r.text[:200]}")
            if r.status_code >= 500:
                raise RuntimeError(f"{r.status_code} server: {r.text[:200]}")
            if r.status_code != 200:
                raise RuntimeError(f"Gemini HTTP {r.status_code}: {r.text[:500]}")
            return r.json()

        raw = with_retry(_call, max_retries=self.max_retries, logger=self.logger)
        self.budget.record_call()

        parsed = self._extract_json(raw)
        result = {
            "raw_response": raw,
            "parsed": parsed,
            "cached": False,
            "prompt_id": prompt_id,
        }
        self.cache.set(cache_key, result)
        if self.logger:
            self.logger.info(f"[api-ok] {image_path.name} ({prompt_id})")
        return result

    def generate_text(self, prompt, prompt_id="master_v1"):
        """Pure text generation for master prompt merge."""
        cache_key = self.cache.hash_text(prompt, prompt_id)
        cached = self.cache.get(cache_key)
        if cached is not None:
            cached["cached"] = True
            return cached

        self.budget.check_budget()
        self.budget.wait_slot()

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "topP": 0.9,
                "maxOutputTokens": 2048,
                "responseMimeType": "application/json",
            },
        }

        def _call():
            r = requests.post(
                self._url(),
                json=payload,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"},
            )
            if r.status_code == 429:
                raise RuntimeError(f"429 rate-limit: {r.text[:200]}")
            if r.status_code >= 500:
                raise RuntimeError(f"{r.status_code} server: {r.text[:200]}")
            if r.status_code != 200:
                raise RuntimeError(f"Gemini HTTP {r.status_code}: {r.text[:500]}")
            return r.json()

        raw = with_retry(_call, max_retries=self.max_retries, logger=self.logger)
        self.budget.record_call()
        parsed = self._extract_json(raw)
        result = {"raw_response": raw, "parsed": parsed, "cached": False,
                  "prompt_id": prompt_id}
        self.cache.set(cache_key, result)
        return result

    @staticmethod
    def _extract_json(raw):
        """Extract text from Gemini response, try JSON parse, fallback to text."""
        try:
            text = raw["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError):
            return {"_error": "no_candidate", "_raw_keys": list(raw.keys()) if isinstance(raw, dict) else None}
        text = text.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            lines = text.splitlines()
            lines = [ln for ln in lines if not ln.startswith("```")]
            text = "\n".join(lines).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find first { ... last }
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start:end + 1])
                except Exception:
                    pass
            return {"_error": "invalid_json", "_text": text}
