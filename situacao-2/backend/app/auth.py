"""Autenticação e sessão do painel administrativo."""

from __future__ import annotations

import hmac
import secrets
from functools import wraps
from typing import Callable

import bcrypt
from flask import g, request, session

from .db import fetch_one, get_db
from .errors import ApiError
from .utils import iso, now_sp, valid_email

SESSION_ADMIN_KEY = "admin_id"
SESSION_CSRF_KEY = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"


def authenticate(email: str, password: str) -> dict:
    email = valid_email(email)
    if not isinstance(password, str) or not password:
        raise ApiError(
            "DADOS_INVALIDOS",
            details=[{"field": "password", "message": "Informe a senha."}],
        )
    row = fetch_one("select * from public.admin_users where email = %s", [email])
    if not row or not bcrypt.checkpw(password.encode("utf-8"), row["password_hash"].encode("utf-8")):
        raise ApiError("CREDENCIAIS_INVALIDAS")
    if not row["is_active"]:
        raise ApiError("ACESSO_NEGADO")
    fetch_one(
        "update public.admin_users set last_login_at = %s where id = %s returning id",
        [now_sp(), row["id"]],
    )
    return row


def start_session(user: dict) -> str:
    session.clear()
    session.permanent = True
    session[SESSION_ADMIN_KEY] = str(user["id"])
    token = secrets.token_urlsafe(32)
    session[SESSION_CSRF_KEY] = token
    return token


def end_session() -> None:
    session.clear()


def current_admin() -> dict | None:
    admin_id = session.get(SESSION_ADMIN_KEY)
    if not admin_id:
        return None
    if "current_admin" not in g:
        g.current_admin = fetch_one(
            "select id, name, email, role, is_active, last_login_at from public.admin_users where id = %s",
            [admin_id],
        )
    return g.current_admin


def serialize_user(user: dict) -> dict:
    return {
        "id": str(user["id"]),
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "last_login_at": iso(user.get("last_login_at")),
    }


def csrf_token() -> str:
    token = session.get(SESSION_CSRF_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[SESSION_CSRF_KEY] = token
    return token


def login_required(view: Callable):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_admin()
        if not user:
            raise ApiError("NAO_AUTORIZADO")
        if not user["is_active"]:
            session.clear()
            raise ApiError("ACESSO_NEGADO")
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            sent = request.headers.get(CSRF_HEADER, "")
            expected = session.get(SESSION_CSRF_KEY, "")
            if not expected or not hmac.compare_digest(sent, expected):
                raise ApiError(
                    "ACESSO_NEGADO",
                    message="Sessão inválida. Atualize a página e tente novamente.",
                )
        return view(*args, **kwargs)

    return wrapped
