"""Acesso ao PostgreSQL.

Cada requisição usa uma conexão própria em modo autocommit. Operações que
precisam ser atômicas abrem `with db.transaction():`, que inicia e confirma a
transação explicitamente. Isso evita transações implícitas esquecidas em
leituras e mantém o comportamento previsível em testes.
"""

from __future__ import annotations

from typing import Any, Iterable

import psycopg
from psycopg.rows import dict_row
from flask import current_app, g


def get_db() -> psycopg.Connection:
    if "db" not in g:
        url = current_app.config["DATABASE_URL"]
        if not url:
            raise RuntimeError("DATABASE_URL não configurada.")
        g.db = psycopg.connect(url, row_factory=dict_row, autocommit=True)
    return g.db


def close_db(_exception=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def fetch_one(sql: str, params: Iterable[Any] = ()) -> dict | None:
    with get_db().cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchone()


def fetch_all(sql: str, params: Iterable[Any] = ()) -> list[dict]:
    with get_db().cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


def execute(sql: str, params: Iterable[Any] = ()) -> int:
    with get_db().cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.rowcount


def init_app(app) -> None:
    app.teardown_appcontext(close_db)
