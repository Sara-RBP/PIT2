"""Entrega das páginas e dos arquivos estáticos do front-end."""

from __future__ import annotations

from flask import Blueprint, current_app, send_from_directory

bp = Blueprint("pages", __name__)


def _frontend():
    return current_app.config["FRONTEND_DIR"]


@bp.get("/")
def home():
    return send_from_directory(_frontend(), "index.html")


@bp.get("/produto/<slug>")
def product_page(slug: str):
    return send_from_directory(_frontend(), "produto.html")


@bp.get("/carrinho")
def cart_page():
    return send_from_directory(_frontend(), "carrinho.html")


@bp.get("/checkout")
def checkout_page():
    return send_from_directory(_frontend(), "checkout.html")


@bp.get("/pedido")
def order_page():
    return send_from_directory(_frontend(), "pedido.html")


@bp.get("/admin")
@bp.get("/admin/")
def admin_page():
    return send_from_directory(_frontend() + "/admin", "index.html")


@bp.get("/admin/login")
def admin_login_page():
    return send_from_directory(_frontend() + "/admin", "login.html")


@bp.get("/css/<path:filename>")
def css(filename: str):
    return send_from_directory(_frontend() + "/css", filename)


@bp.get("/js/<path:filename>")
def js(filename: str):
    return send_from_directory(_frontend() + "/js", filename)


@bp.get("/assets/<path:filename>")
def assets(filename: str):
    return send_from_directory(_frontend() + "/assets", filename)


@bp.get("/favicon.ico")
def favicon():
    return send_from_directory(_frontend() + "/assets", "favicon.svg", mimetype="image/svg+xml")
