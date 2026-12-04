"""Idempotência em memória para o checkout.

O contrato prevê `Idempotency-Key`. Como o esquema tem exatamente 12 tabelas e
não possui tabela de idempotência, a implementação acadêmica guarda a resposta
por alguns minutos no processo. Em produção, a recomendação é persistir a chave
com restrição única (ou usar o recurso do banco/plataforma).
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import OrderedDict

_LOCK = threading.Lock()
_CACHE: "OrderedDict[str, tuple[float, str, dict]]" = OrderedDict()
_TTL_SECONDS = 15 * 60
_MAX_ENTRIES = 500


def _fingerprint(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get(key: str, payload: dict) -> dict | None:
    if not key:
        return None
    now = time.monotonic()
    with _LOCK:
        entry = _CACHE.get(key)
        if not entry:
            return None
        created, fingerprint, response = entry
        if now - created > _TTL_SECONDS or fingerprint != _fingerprint(payload):
            _CACHE.pop(key, None)
            return None
        _CACHE.move_to_end(key)
        return response


def put(key: str, payload: dict, response: dict) -> None:
    if not key:
        return
    with _LOCK:
        _CACHE[key] = (time.monotonic(), _fingerprint(payload), response)
        _CACHE.move_to_end(key)
        while len(_CACHE) > _MAX_ENTRIES:
            _CACHE.popitem(last=False)


def clear() -> None:
    with _LOCK:
        _CACHE.clear()
