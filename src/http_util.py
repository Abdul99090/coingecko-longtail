"""Minimal stdlib HTTP JSON helper with polite rate handling.

- Enforces a minimum interval between live requests (per client instance).
- Retries on HTTP 429 / 5xx with exponential backoff, honouring Retry-After.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

USER_AGENT = "solana-dd-agent/0.1 (CoinGecko Long Tail hackathon)"


class HttpError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status = status
        self.body = body


class RateLimiter:
    def __init__(self, min_interval_seconds: float):
        self.min_interval = min_interval_seconds
        self._last = 0.0

    def wait(self) -> None:
        now = time.monotonic()
        gap = self.min_interval - (now - self._last)
        if gap > 0:
            time.sleep(gap)
        self._last = time.monotonic()


def request_json(method: str, url: str, headers: dict | None = None,
                 payload: dict | None = None, limiter: RateLimiter | None = None,
                 timeout: float = 30.0, max_retries: int = 3):
    headers = dict(headers or {})
    headers.setdefault("User-Agent", USER_AGENT)
    headers.setdefault("Accept", "application/json")
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    attempt = 0
    while True:
        if limiter is not None:
            limiter.wait()
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8", "replace")
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if not retryable or attempt >= max_retries:
                raise HttpError(exc.code, text) from exc
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            delay = float(retry_after) if retry_after else min(2 ** attempt * 2.0, 20.0)
            time.sleep(delay)
            attempt += 1
        except urllib.error.URLError as exc:
            if attempt >= max_retries:
                raise HttpError(0, str(exc)) from exc
            time.sleep(min(2 ** attempt * 2.0, 20.0))
            attempt += 1
