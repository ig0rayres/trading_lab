from __future__ import annotations

import hashlib
import hmac
import os
import time
from collections.abc import Callable

ENV_OPERATOR_PASSWORD = 'DASHBOARD_OPERATOR_PASSWORD'
ENV_LOGIN_MAX_ATTEMPTS = 'DASHBOARD_LOGIN_MAX_ATTEMPTS'
ENV_LOGIN_LOCKOUT_SEC = 'DASHBOARD_LOGIN_LOCKOUT_SEC'

_process_lockout = None


def _password_digest(password: str) -> bytes:
    return hashlib.sha256(password.encode('utf-8')).digest()


def verify_operator_password(submitted: str, configured: str) -> bool:
    return hmac.compare_digest(_password_digest(submitted), _password_digest(configured))


def operator_password_from_env(env=None) -> str | None:
    env = env or os.environ
    raw = env.get(ENV_OPERATOR_PASSWORD, '')
    if raw is None:
        return None
    value = str(raw).strip()
    return value if value else None


def _positive_int_env(env: dict, key: str) -> int | None:
    raw = env.get(key)
    if raw is None:
        return None
    text = str(raw).strip()
    if not text.isdigit():
        return None
    value = int(text)
    return value if value > 0 else None


def lockout_settings_from_env(env=None) -> tuple[int, int] | None:
    env = env or os.environ
    max_attempts = _positive_int_env(env, ENV_LOGIN_MAX_ATTEMPTS)
    lockout_sec = _positive_int_env(env, ENV_LOGIN_LOCKOUT_SEC)
    if max_attempts is None or lockout_sec is None:
        return None
    return max_attempts, lockout_sec


class LoginLockoutState:
    def __init__(self, *, now_fn: Callable[[], float] | None = None):
        self._now = now_fn or time.monotonic
        self._entries: dict[str, tuple[int, float]] = {}

    def is_locked(self, client_key: str) -> bool:
        entry = self._entries.get(client_key)
        if not entry:
            return False
        _, locked_until = entry
        now = self._now()
        if locked_until > now:
            return True
        if locked_until > 0:
            del self._entries[client_key]
        return False

    def register_failure(self, client_key: str, max_attempts: int, lockout_sec: int) -> None:
        if self.is_locked(client_key):
            return
        failures, _ = self._entries.get(client_key, (0, 0.0))
        failures += 1
        locked_until = self._now() + lockout_sec if failures >= max_attempts else 0.0
        self._entries[client_key] = (failures, locked_until)

    def clear(self, client_key: str) -> None:
        self._entries.pop(client_key, None)


def process_lockout() -> LoginLockoutState:
    global _process_lockout
    if _process_lockout is None:
        _process_lockout = LoginLockoutState()
    return _process_lockout


def reset_process_lockout_for_tests() -> None:
    global _process_lockout
    _process_lockout = None


def install_process_lockout_for_tests(state: LoginLockoutState) -> None:
    global _process_lockout
    _process_lockout = state