"""Tiny file-based JSON cache.

Every API response is stored with its fetch timestamp so that (a) we stay
polite with rate limits and hackathon quota, and (b) every figure in a memo
can be traced back to the exact response it came from.
"""

from __future__ import annotations

import hashlib
import json
import os
import time

from . import config

CACHE_DIR = os.path.join(config.PROJECT_ROOT, ".cache")


def _path(key: str) -> str:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, digest + ".json")


def get_entry(key: str, ttl_seconds: float) -> dict | None:
    """Return {'fetched_at': epoch, 'data': ...} if a fresh entry exists."""
    try:
        with open(_path(key), "r", encoding="utf-8") as fh:
            entry = json.load(fh)
        if time.time() - entry["fetched_at"] <= ttl_seconds:
            return entry
    except (FileNotFoundError, ValueError, KeyError):
        pass
    return None


def get(key: str, ttl_seconds: float):
    entry = get_entry(key, ttl_seconds)
    return entry["data"] if entry else None


def put(key: str, data) -> float:
    os.makedirs(CACHE_DIR, exist_ok=True)
    fetched_at = time.time()
    tmp = _path(key) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"fetched_at": fetched_at, "data": data}, fh)
    os.replace(tmp, _path(key))
    return fetched_at
