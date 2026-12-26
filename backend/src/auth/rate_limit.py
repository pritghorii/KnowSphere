import math
import time
from threading import Lock

from fastapi import HTTPException


class RateLimiter:

    def __init__(self, max_keys: int = 10000):
        self.entries: dict[str, tuple[int, float]] = {}
        self.lock = Lock()
        self.max_keys = max_keys
        self.last_cleanup = 0.0

    def check(
        self,
        key: str,
        limit: int,
        window: int
    ):
        now = time.monotonic()

        with self.lock:
            if (
                now - self.last_cleanup >= 60
                or len(self.entries) >= self.max_keys
            ):
                self.entries = {
                    entry_key: entry
                    for entry_key, entry in self.entries.items()
                    if entry[1] > now
                }

                self.last_cleanup = now

            count, expires_at = self.entries.get(
                key,
                (0, now + window)
            )

            if expires_at <= now:
                count = 0
                expires_at = now + window

            if key not in self.entries:
                if len(self.entries) >= self.max_keys:
                    raise HTTPException(
                        status_code=429,
                        detail="Too many requests",
                        headers={"Retry-After": "60"}
                    )

            if count >= limit:
                retry_after = max(
                    1,
                    math.ceil(expires_at - now)
                )

                raise HTTPException(
                    status_code=429,
                    detail="Too many requests. Try again later.",
                    headers={
                        "Retry-After": str(retry_after)
                    }
                )

            self.entries[key] = (
                count + 1,
                expires_at
            )


rate_limiter = RateLimiter()