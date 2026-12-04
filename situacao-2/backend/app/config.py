"""Configuração da aplicação Sara Cupcakes."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # situacao-2/
FRONTEND_DIR = BASE_DIR / "frontend"
UPLOAD_DIR = FRONTEND_DIR / "assets" / "img" / "produtos"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DATABASE_URL = os.environ.get("DATABASE_URL", "")
    VIACEP_BASE_URL = os.environ.get("VIACEP_BASE_URL", "https://viacep.com.br/ws")
    VIACEP_TIMEOUT = float(os.environ.get("VIACEP_TIMEOUT", "4"))
    RATELIMIT_ENABLED = os.environ.get("RATELIMIT_ENABLED", "1") == "1"
    # Serve as páginas do front-end (usado no desenvolvimento e no modo
    # "tudo num serviço"). Em produção com front-end separado (Vercel),
    # defina SERVE_FRONTEND=0 para o Railway responder apenas /api/v1/*.
    SERVE_FRONTEND = os.environ.get("SERVE_FRONTEND", "1") == "1"
    SESSION_COOKIE_NAME = os.environ.get("SESSION_COOKIE_NAME", "sara_admin_session")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024
    FRONTEND_DIR = str(FRONTEND_DIR)
    UPLOAD_DIR = str(UPLOAD_DIR)
    # Armazenamento de imagens no Supabase Storage (opcional).
    # Sem SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY o upload continua em disco local.
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
    SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_STORAGE_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "produtos")
    SUPABASE_STORAGE_TIMEOUT = float(os.environ.get("SUPABASE_STORAGE_TIMEOUT", "15"))
    TIME_ZONE = "America/Sao_Paulo"
    JSON_AS_ASCII = False
    PROPAGATE_EXCEPTIONS = False
