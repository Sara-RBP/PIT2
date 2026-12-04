"""Fábrica da aplicação Flask da Sara Cupcakes."""

from __future__ import annotations

import logging
from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID

from flask import Flask, jsonify, request
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from .config import Config
from .db import init_app as init_db
from .errors import ApiError


class SaraJSONProvider(DefaultJSONProvider):
    sort_keys = False

    def default(self, obj):
        if isinstance(obj, UUID):
            return str(obj)
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, (datetime, date, time)):
            return obj.isoformat()
        return super().default(obj)


def create_app(config_object: type[Config] | None = None, overrides: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_object or Config)
    if overrides:
        app.config.update(overrides)
    app.json = SaraJSONProvider(app)
    app.config["SESSION_COOKIE_NAME"] = app.config.get(
        "SESSION_COOKIE_NAME", "sara_admin_session"
    )

    init_db(app)

    from .routes.admin import bp as admin_bp
    from .routes.public import bp as public_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)

    # O front-end é servido pelo próprio Flask apenas quando SERVE_FRONTEND=1
    # (desenvolvimento ou tudo num serviço). Com 0, o app responde somente
    # /api/v1/* — ideal para back-end dedicado atrás de um front estático.
    if app.config.get("SERVE_FRONTEND", True):
        from .routes.pages import bp as pages_bp

        app.register_blueprint(pages_bp)

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return error.to_response()

    @app.errorhandler(RequestEntityTooLarge)
    def handle_too_large(_error):
        return ApiError("ARQUIVO_INVALIDO", message="O arquivo deve ter no máximo 4 MB.").to_response()

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        if request.path.startswith("/api/"):
            code = {
                404: "NAO_ENCONTRADO",
                405: "METODO_NAO_PERMITIDO",
                401: "NAO_AUTORIZADO",
                403: "ACESSO_NEGADO",
            }.get(error.code, "DADOS_INVALIDOS")
            return ApiError(code, message=error.description or "Não foi possível concluir a operação.").to_response()
        return error

    @app.errorhandler(Exception)
    def handle_unexpected(error: Exception):
        app.logger.exception("Erro inesperado: %s", error)
        if request.path.startswith("/api/"):
            return ApiError("SERVICO_INDISPONIVEL").to_response()
        return (
            "<!doctype html><html lang='pt-BR'><meta charset='utf-8'>"
            "<title>Erro inesperado</title><body><h1>Algo deu errado</h1>"
            "<p>Tente novamente em instantes.</p><a href='/'>Voltar à loja</a></body></html>",
            500,
        )

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; connect-src 'self'; font-src 'self'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        if request.path.startswith("/api/") or response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-store"
        elif request.path.startswith(("/css/", "/js/", "/assets/")):
            response.headers["Cache-Control"] = "public, max-age=86400"
        return response

    if not app.debug:
        logging.getLogger("werkzeug").setLevel(logging.INFO)

    return app
