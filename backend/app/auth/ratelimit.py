import threading
from datetime import datetime, timedelta

from app.timeutil import now_paris


class LoginRateLimiter:
    """In-memory limiter counting failed logins per (ip, email)."""

    def __init__(self, max_failures: int = 5, window: timedelta = timedelta(minutes=15)):
        self.max_failures = max_failures
        self.window = window
        self._failures: dict[tuple[str, str], list[datetime]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: tuple[str, str]) -> list[datetime]:
        cutoff = now_paris() - self.window
        recent = [t for t in self._failures.get(key, []) if t > cutoff]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def is_limited(self, ip: str, email: str) -> bool:
        with self._lock:
            return len(self._recent((ip, email.lower()))) >= self.max_failures

    def record_failure(self, ip: str, email: str) -> None:
        with self._lock:
            key = (ip, email.lower())
            self._recent(key)
            self._failures.setdefault(key, []).append(now_paris())

    def reset(self, ip: str, email: str) -> None:
        with self._lock:
            self._failures.pop((ip, email.lower()), None)
