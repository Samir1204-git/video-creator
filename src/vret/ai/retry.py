"""Exponential backoff retry for Gemini API calls."""
import time


def with_retry(fn, max_retries=3, base_delay=2.0, logger=None):
    """
    Call fn(), retry with exponential backoff on transient errors.
    Retries on 429 / 500 / 503 / network errors.
    """
    last_exc = None
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            last_exc = e
            msg = str(e).lower()
            transient = any(x in msg for x in [
                "429", "500", "502", "503", "504",
                "timeout", "connection", "temporarily"
            ])
            if not transient or attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            if logger:
                logger.warning(
                    f"Transient error (attempt {attempt+1}/{max_retries}): {e} "
                    f"— retrying in {delay:.1f}s"
                )
            time.sleep(delay)
    if last_exc:
        raise last_exc
