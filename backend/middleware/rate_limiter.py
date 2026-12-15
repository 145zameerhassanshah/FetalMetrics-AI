import time

from collections import deque
from threading import Lock

from fastapi import HTTPException, Request

from backend.config.security import security_config


_attempts: dict[str, deque] = {}

_lock = Lock()

MAX_TRACKED_KEYS = 10000


def check_login_limit(
    request: Request,
    email: str,
):

    now = time.monotonic()

    cutoff = (
        now - security_config.LOGIN_WINDOW_SECONDS
    )

    client_ip = (
        request.client.host
        if request.client
        else "unknown"
    )

    limits = (
        (
            f"account:{email}",
            security_config.LOGIN_MAX_ATTEMPTS,
        ),
        (
            f"ip:{client_ip}",
            security_config.IP_MAX_ATTEMPTS,
        ),
    )

    with _lock:

        for key in list(_attempts):

            queue = _attempts[key]

            while queue and queue[0] <= cutoff:
                queue.popleft()

            if not queue:
                del _attempts[key]

        new_keys = sum(
            key not in _attempts
            for key, limit in limits
        )

        if len(_attempts) + new_keys > MAX_TRACKED_KEYS:

            raise HTTPException(
                status_code=429,
                detail="Too many login requests.",
            )

        for key, limit in limits:

            if len(_attempts.get(key, ())) >= limit:

                raise HTTPException(
                    status_code=429,
                    detail="Too many login attempts. Try again later.",
                    headers={"Retry-After": "900"},
                )

        for key, limit in limits:

            _attempts.setdefault(
                key,
                deque(),
            ).append(now)