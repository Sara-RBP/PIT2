"""Rate limit simples em memória para proteger login, CEP e checkout.

O limite é por processo. Em produção com múltiplas instâncias, o ideal é usar
Redis ou o rate limit da plataforma; para o escopo acadêmico desta entrega, o
dicionário protegido por lock é suficiente e não adiciona dependências.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from functools import wraps
from typing import Callable

from flask import current_app, request

from .errors import ApiError

_LOCK = threading.Lock()
_HITS: dict[str, deque[float]] = defaultdict(deque)


def _client_ip() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "desconhecido"


def check_limit(scope: str, *, limit: int, window_seconds: int = 60, key: str | None = None) -> None:
    if not current_app.config.get("RATELIMIT_ENABLED", True):
        return
    bucket = f"{scope}:{key or _client_ip()}"
    now = time.monotonic()
    with _LOCK:
        hits = _HITS[bucket]
        while hits and now - hits[0] > window_seconds:
            hits.popleft()
        if len(hits) >= limit:
            retry = max(1, int(window_seconds - (now - hits[0])))
            raise ApiError(
                "LIMITE_REQUISICOES",
                message=f"Muitas tentativas. Aguarde {retry} segundo(s) e tente novamente.",
            )
        hits.append(now)


def reset_limits() -> None:
    with _LOCK:
        _HITS.clear()


def rate_limit(scope: str, *, limit: int, window_seconds: int = 60, by: str | None = None):
    """Decorator de rate limit. `by='email'` usa o e-mail do corpo JSON."""

    def decorator(view: Callable):
        @wraps(view)
        def wrapped(*args, **kwargs):
            key = None
            if by == "email":
                payload = request.get_json(silent=True) or {}
                key = str(payload.get("email") or "").strip().lower() or None
            check_limit(scope, limit=limit, window_seconds=window_seconds, key=key)
            return view(*args, **kwargs)

        return wrapped

    return decorator
