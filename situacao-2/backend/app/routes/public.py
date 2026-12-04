"""Rotas públicas da API."""

from __future__ import annotations

from datetime import date, timedelta

from flask import Blueprint, jsonify, request

from .. import idempotency
from ..errors import ApiError, invalid
from ..ratelimit import check_limit
from ..services import catalog, cep, checkout, orders, settings, slots
from ..utils import normalize_cep, parse_date, safe_int, valid_email
from ..validators import checkout_payload

bp = Blueprint("public", __name__, url_prefix="/api/v1")


def ok(data, status: int = 200):
    return jsonify({"data": data}), status


def ok_list(items, *, page: int, per_page: int, total: int, meta: dict | None = None):
    payload = {"data": items, "meta": {"page": page, "per_page": per_page, "total": total}}
    if meta:
        payload["meta"].update(meta)
    return jsonify(payload), 200


@bp.get("/health")
def health():
    return ok({"status": "ok", "service": "Sara Cupcakes API"})


@bp.get("/store/public")
def store_public():
    return ok(settings.public_settings())


@bp.get("/categories")
def categories():
    return ok(catalog.list_categories())


@bp.get("/products")
def products():
    page = max(1, safe_int(request.args.get("page"), 1))
    per_page = min(100, max(1, safe_int(request.args.get("per_page"), 20)))
    q = (request.args.get("q") or "").strip() or None
    category = (request.args.get("category") or "").strip() or None
    items, total = catalog.list_products(q=q, category=category, page=page, per_page=per_page)
    return ok_list(items, page=page, per_page=per_page, total=total)


@bp.get("/products/<slug>")
def product_detail(slug: str):
    return ok(catalog.get_product_by_slug(slug))


@bp.get("/delivery/cep/<cep_value>")
def delivery_cep(cep_value: str):
    check_limit("cep", limit=30, window_seconds=60)
    return ok(cep.validate_delivery_cep(cep_value))


@bp.get("/delivery/slots")
def delivery_slots():
    start = parse_date(request.args.get("date")) if request.args.get("date") else None
    days = min(30, max(1, safe_int(request.args.get("days"), 7)))
    items, meta = slots.list_public_slots(start, days)
    return ok_list(items, page=1, per_page=len(items), total=len(items), meta=meta)


@bp.post("/checkout/preview")
def checkout_preview():
    check_limit("preview", limit=30, window_seconds=60)
    payload = checkout_payload(request.get_json(silent=True))
    return ok(checkout.build_preview(payload))


@bp.post("/orders")
def create_order():
    check_limit("orders", limit=10, window_seconds=60)
    payload = checkout_payload(request.get_json(silent=True))
    key = (request.headers.get("Idempotency-Key") or "").strip()
    cached = idempotency.get(key, payload)
    if cached:
        return ok(cached, 200)
    result = checkout.create_order(payload)
    idempotency.put(key, payload, result)
    return ok(result, 201)


def _lookup_payload() -> tuple[int, str]:
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        raise invalid("body", "Envie um objeto JSON.")
    try:
        number = int(data.get("order_number"))
    except (TypeError, ValueError):
        raise invalid("order_number", "Informe o número do pedido.")
    if number <= 0:
        raise invalid("order_number", "Informe o número do pedido.")
    email = valid_email(data.get("email"))
    return number, email


@bp.post("/orders/lookup")
def lookup_order_post():
    check_limit("lookup", limit=20, window_seconds=60)
    number, email = _lookup_payload()
    return ok(orders.lookup_order(number, email))


@bp.get("/orders/<int:order_number>")
def lookup_order_get(order_number: int):
    check_limit("lookup", limit=20, window_seconds=60)
    email = valid_email(request.args.get("email"))
    return ok(orders.lookup_order(order_number, email))
