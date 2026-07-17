"""Budget & rate limit tracker for Gemini API."""
import time
from collections import deque


class BudgetTracker:
    """
    Tracks:
    - Requests per minute (default 15 for Gemini 2.0 Flash free tier)
    - Daily request cap (default 1500)
    - Optional USD budget (Gemini Flash free tier = $0, but tracked anyway)
    """

    # Gemini 2.0 Flash free tier: $0 per call. Paid tier reference (per 1M tokens):
    # input $0.10, output $0.40. We approximate ~500 tokens per image request.
    APPROX_TOKENS_PER_CALL = 800  # in+out approx
    PAID_USD_PER_CALL = (500 * 0.10 + 300 * 0.40) / 1_000_000  # ~= $0.000170

    def __init__(self, rate_per_min=15, daily_cap=1500, usd_cap=1.0,
                 free_tier=True, logger=None):
        self.rate_per_min = rate_per_min
        self.daily_cap = daily_cap
        self.usd_cap = usd_cap
        self.free_tier = free_tier
        self.window = deque()  # timestamps of last-minute calls
        self.day_count = 0
        self.total_calls = 0
        self.total_usd = 0.0
        self.logger = logger

    def _log(self, msg):
        if self.logger:
            self.logger.info(msg)

    def wait_slot(self):
        """Block until rate-limit window has a free slot."""
        now = time.time()
        while self.window and now - self.window[0] > 60:
            self.window.popleft()
        if len(self.window) >= self.rate_per_min:
            sleep_for = 60 - (now - self.window[0]) + 0.1
            self._log(f"Rate limit hit — sleeping {sleep_for:.1f}s")
            time.sleep(max(sleep_for, 0))
            return self.wait_slot()
        self.window.append(time.time())

    def check_budget(self):
        """Raise if daily / usd cap exceeded."""
        if self.day_count >= self.daily_cap:
            raise RuntimeError(
                f"Daily Gemini cap reached ({self.daily_cap} calls). "
                "Reset at midnight PST."
            )
        if not self.free_tier and self.total_usd >= self.usd_cap:
            raise RuntimeError(
                f"USD budget cap reached (${self.total_usd:.4f} / ${self.usd_cap})"
            )

    def record_call(self):
        self.day_count += 1
        self.total_calls += 1
        if not self.free_tier:
            self.total_usd += self.PAID_USD_PER_CALL

    def summary(self):
        return {
            "total_calls": self.total_calls,
            "day_count": self.day_count,
            "estimated_usd": round(self.total_usd, 6),
            "free_tier": self.free_tier,
        }
