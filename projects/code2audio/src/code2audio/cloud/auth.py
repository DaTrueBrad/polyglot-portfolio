"""Passphrase authentication, stateless HMAC session tokens, and IP rate limiting."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode((encoded + padding).encode("ascii"))


@dataclass
class VerifiedSession:
    issued_at: int
    expires_at: int

    @property
    def expires_at_iso(self) -> str:
        return datetime.fromtimestamp(self.expires_at, tz=timezone.utc).isoformat()


class SlidingWindowRateLimiter:
    """In-memory per-IP + global sliding window limiter for passphrase unlock attempts."""

    def __init__(
        self,
        *,
        max_attempts: int = 8,
        window_seconds: int = 900,
        global_max_attempts: int = 25,
        max_tracked_keys: int = 2048,
    ) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.global_max_attempts = max(global_max_attempts, max_attempts)
        self.max_tracked_keys = max(64, max_tracked_keys)
        self._attempts: OrderedDict[str, deque[float]] = OrderedDict()
        self._global_attempts: deque[float] = deque()

    def _prune_deque(self, bucket: deque[float], now: float) -> deque[float]:
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        return bucket

    def _prune(self, key: str, now: float) -> deque[float]:
        bucket = self._attempts.get(key)
        if bucket is None:
            return deque()
        self._prune_deque(bucket, now)
        if not bucket:
            self._attempts.pop(key, None)
            return deque()
        self._attempts.move_to_end(key)
        return bucket

    def is_limited(self, key: str) -> bool:
        now = time.monotonic()
        self._prune_deque(self._global_attempts, now)
        if len(self._global_attempts) >= self.global_max_attempts:
            return True
        bucket = self._prune(key, now)
        return len(bucket) >= self.max_attempts

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        self._prune_deque(self._global_attempts, now)
        self._global_attempts.append(now)

        bucket = self._attempts.get(key)
        if bucket is None:
            if len(self._attempts) >= self.max_tracked_keys:
                self._attempts.popitem(last=False)
            bucket = deque()
            self._attempts[key] = bucket
        else:
            self._prune_deque(bucket, now)
            self._attempts.move_to_end(key)
        bucket.append(now)

    def clear(self, key: str) -> None:
        self._attempts.pop(key, None)


class StudioAuthManager:
    """Validates owner passphrase and signs/verifies short-lived studio bearer tokens."""

    def __init__(
        self,
        *,
        passphrase: Optional[str] = None,
        passphrase_sha256: Optional[str] = None,
        token_secret: Optional[str] = None,
        ttl_seconds: int = 7200,
        rate_limiter: Optional[SlidingWindowRateLimiter] = None,
    ) -> None:
        self._passphrase = (
            passphrase
            if passphrase is not None
            else os.environ.get("STUDIO_PASSPHRASE", "").strip()
        )
        self._passphrase_sha256 = (
            passphrase_sha256
            if passphrase_sha256 is not None
            else os.environ.get("STUDIO_PASSPHRASE_SHA256", "").strip().lower()
        )
        raw_secret = (
            token_secret
            if token_secret is not None
            else os.environ.get("STUDIO_TOKEN_SECRET", "").strip()
        )
        self.ttl_seconds = max(300, ttl_seconds)
        self.rate_limiter = rate_limiter or SlidingWindowRateLimiter()

        if raw_secret:
            self._signing_key = raw_secret.encode("utf-8")
        elif self._passphrase:
            self._signing_key = hmac.new(
                self._passphrase.encode("utf-8"),
                b"code2audio-studio-token-v1",
                hashlib.sha256,
            ).digest()
        elif self._passphrase_sha256:
            self._signing_key = hmac.new(
                self._passphrase_sha256.encode("utf-8"),
                b"code2audio-studio-token-v1",
                hashlib.sha256,
            ).digest()
        else:
            self._signing_key = b""

    @property
    def is_configured(self) -> bool:
        return bool(self._passphrase or self._passphrase_sha256)

    def verify_passphrase(self, candidate: str) -> bool:
        """Constant-time passphrase check. Fails closed if unconfigured."""
        if not self.is_configured or not candidate:
            return False
        if self._passphrase_sha256:
            digest = hashlib.sha256(candidate.encode("utf-8")).hexdigest().lower()
            return hmac.compare_digest(digest, self._passphrase_sha256)
        return hmac.compare_digest(candidate, self._passphrase)

    def issue_token(self, *, now: Optional[int] = None) -> tuple[str, VerifiedSession]:
        if not self._signing_key:
            raise RuntimeError("Studio auth is not configured.")
        iat = int(time.time()) if now is None else now
        exp = iat + self.ttl_seconds
        payload = {"sub": "studio-owner", "iat": iat, "exp": exp}
        body_b64 = _b64url_encode(
            json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        )
        sig = hmac.new(self._signing_key, body_b64.encode("ascii"), hashlib.sha256).digest()
        token = f"{body_b64}.{_b64url_encode(sig)}"
        return token, VerifiedSession(issued_at=iat, expires_at=exp)

    def verify_token(self, token: Optional[str], *, now: Optional[int] = None) -> Optional[VerifiedSession]:
        if not token or not self._signing_key or "." not in token:
            return None
        parts = token.split(".", 1)
        if len(parts) != 2:
            return None
        body_b64, sig_b64 = parts
        expected_sig = hmac.new(
            self._signing_key, body_b64.encode("ascii"), hashlib.sha256
        ).digest()
        try:
            provided_sig = _b64url_decode(sig_b64)
        except Exception:
            return None
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        try:
            payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
        except Exception:
            return None
        if payload.get("sub") != "studio-owner":
            return None
        exp = int(payload.get("exp", 0))
        iat = int(payload.get("iat", 0))
        current = int(time.time()) if now is None else now
        if current >= exp:
            return None
        return VerifiedSession(issued_at=iat, expires_at=exp)
