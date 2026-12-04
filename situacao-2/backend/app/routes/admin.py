"""Rotas administrativas da API."""

from __future__ import annotations

import json

from flask import Blueprint, jsonify, request

from ..auth import (
    authenticate,
    csrf_token,
    current_admin,
    end_session,
    login_required,
    serialize_user,
    start_session,
)
from ..errors import ApiError, invalid
from ..ratelimit import rate_limit
from ..services import catalog, coupons, orders, settings, slots
from ..uploads import save_product_image
from ..utils import parse_bool, parse_date, parse_uuid, safe_int
from ..validators import (
    business_hours_payload,
    category_payload,
    coupon_payload,
    product_payload,
    settings_payload,
    stock_payload,
)

bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")


def ok(data, status: int = 200):
    return jsonify({"data": data}), status


def no_content():
    return "", 204


def _body() -> dict:
    if request.mimetype == "multipart/form-data":
        data = request.form.to_dict(flat=True)
        category_ids = request.form.getlist("category_ids")
        if not category_ids and data.get("category_ids"):
            raw = data["category_ids"]
            try:
                parsed = json.loads(raw)
                category_ids = parsed if isinstance(parsed, list) else [raw]
            except ValueError:
                category_ids = [value for value in raw.split(",") if value]
        if category_ids:
            data["category_ids"] = category_ids
        return data
    data = request.get_json(silent=True)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise invalid("body", "Envie um objeto JSON.")
    return data


def _order_status(value: str | None) -> str | None:
    if not value:
        return None
    if value not in orders.STATUS_LABELS:
        raise invalid("status", "Status inválido.")
    return value


@bp.post("/login")
@rate_limit("login", limit=5, window_seconds=60, by="email")
def login():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        raise invalid("body", "Envie um objeto JSON.")
    user = authenticate(str(data.get("email") or ""), data.get("password") or "")
    token = start_session(user)
    return ok({"user": serialize_user(user), "csrf_token": token})


@bp.post("/logout")
@login_required
def logout():
    end_session()
    return no_content()


@bp.get("/session")
def session_info():
    user = current_admin()
    if not user or not user["is_active"]:
        return ok({"authenticated": False, "user": None})
    return ok({"authenticated": True, "user": serialize_user(user), "csrf_token": csrf_token()})


@bp.get("/dashboard")
@login_required
def dashboard():
    return ok(orders.get_dashboard())


@bp.get("/settings")
@login_required
def get_settings():
    return ok(settings.admin_settings())


@bp.put("/settings")
@login_required
def put_settings():
    payload = settings_payload(_body())
    return ok(settings.update_settings(payload))


@bp.get("/business-hours")
@login_required
def get_business_hours():
    return ok(settings.business_hours_public())


@bp.put("/business-hours")
@login_required
def put_business_hours():
    hours = business_hours_payload(_body())
    return ok(settings.update_business_hours(hours))


@bp.get("/categories")
@login_required
def list_categories():
    return ok(catalog.list_categories())


@bp.post("/categories")
@login_required
def create_category():
    return ok(catalog.create_category(category_payload(_body())), 201)


@bp.put("/categories/<category_id>")
@login_required
def update_category(category_id: str):
    category_id = parse_uuid(category_id, "category_id")
    return ok(catalog.update_category(category_id, category_payload(_body(), partial=True)))


@bp.delete("/categories/<category_id>")
@login_required
def delete_category(category_id: str):
    catalog.delete_category(parse_uuid(category_id, "category_id"))
    return no_content()


@bp.get("/products")
@login_required
def list_products():
    page = max(1, safe_int(request.args.get("page"), 1))
    per_page = min(100, max(1, safe_int(request.args.get("per_page"), 20)))
    is_active = None
    if request.args.get("is_active") in {"0", "1", "true", "false"}:
        is_active = parse_bool(request.args.get("is_active"))
    items, total = catalog.list_products(
        q=(request.args.get("q") or "").strip() or None,
        category=(request.args.get("category") or "").strip() or None,
        page=page,
        per_page=per_page,
        include_inactive=True,
        is_active=is_active,
        include_internal=True,
    )
    return jsonify(
        {"data": items, "meta": {"page": page, "per_page": per_page, "total": total}}
    ), 200


@bp.get("/products/<product_id>")
@login_required
def get_product(product_id: str):
    return ok(catalog.get_product_by_id(parse_uuid(product_id, "product_id")))


@bp.post("/products")
@login_required
def create_product():
    data = _body()
    payload = product_payload(data)
    payload["image_url"] = save_product_image(request.files.get("image"))
    if data.get("image_url") and not payload["image_url"]:
        payload["image_url"] = str(data["image_url"]).strip() or None
    return ok(catalog.create_product(payload), 201)


@bp.put("/products/<product_id>")
@login_required
def update_product(product_id: str):
    product_id = parse_uuid(product_id, "product_id")
    data = _body()
    payload = product_payload(data, partial=True)
    uploaded = save_product_image(request.files.get("image"))
    if uploaded:
        payload["image_url"] = uploaded
    elif data.get("image_url") is not None:
        payload["image_url"] = str(data.get("image_url") or "").strip() or None
    admin = current_admin()
    return ok(catalog.update_product(product_id, payload, str(admin["id"])))


@bp.delete("/products/<product_id>")
@login_required
def delete_product(product_id: str):
    catalog.deactivate_product(parse_uuid(product_id, "product_id"))
    return no_content()


@bp.patch("/products/<product_id>/stock")
@login_required
def patch_stock(product_id: str):
    product_id = parse_uuid(product_id, "product_id")
    movement = stock_payload(_body())
    admin = current_admin()
    return ok(catalog.adjust_stock(product_id, movement, str(admin["id"])))


@bp.get("/orders")
@login_required
def list_orders():
    page = max(1, safe_int(request.args.get("page"), 1))
    per_page = min(100, max(1, safe_int(request.args.get("per_page"), 20)))
    date_from = parse_date(request.args.get("date_from")) if request.args.get("date_from") else None
    date_to = parse_date(request.args.get("date_to")) if request.args.get("date_to") else None
    if date_from and date_to and date_to < date_from:
        raise invalid("date_to", "A data final deve ser posterior à inicial.")
    items, total = orders.list_admin_orders(
        status=_order_status(request.args.get("status")),
        date_from=date_from,
        date_to=date_to,
        q=(request.args.get("q") or "").strip() or None,
        page=page,
        per_page=per_page,
    )
    return jsonify(
        {"data": items, "meta": {"page": page, "per_page": per_page, "total": total}}
    ), 200


@bp.get("/orders/<order_id>")
@login_required
def get_order(order_id: str):
    row = orders.get_order_row(parse_uuid(order_id, "order_id"))
    if not row:
        raise ApiError("PEDIDO_NAO_ENCONTRADO")
    return ok(orders.serialize_admin_detail(row))


@bp.patch("/orders/<order_id>/confirm-payment")
@login_required
def confirm_payment(order_id: str):
    order_id = parse_uuid(order_id, "order_id")
    data = _body()
    admin = current_admin()
    note = str(data.get("note") or "").strip() or None
    return ok(orders.confirm_payment(order_id, str(admin["id"]), note))


@bp.patch("/orders/<order_id>/status")
@login_required
def change_status(order_id: str):
    order_id = parse_uuid(order_id, "order_id")
    data = _body()
    target = str(data.get("status") or "").strip()
    if not target:
        raise invalid("status", "Informe o novo status.")
    admin = current_admin()
    note = str(data.get("note") or "").strip() or None
    return ok(orders.change_status(order_id, target, str(admin["id"]), note))


@bp.patch("/orders/<order_id>/cancel")
@login_required
def cancel_order(order_id: str):
    order_id = parse_uuid(order_id, "order_id")
    data = _body()
    reason = str(data.get("reason") or "cancelado_pelo_admin").strip()
    admin = current_admin()
    note = str(data.get("note") or "").strip() or None
    return ok(orders.cancel_order(order_id, reason, str(admin["id"]), note))


@bp.get("/coupons")
@login_required
def list_coupons():
    return ok(coupons.list_coupons())


@bp.post("/coupons")
@login_required
def create_coupon():
    return ok(coupons.create_coupon(coupon_payload(_body())), 201)


@bp.put("/coupons/<coupon_id>")
@login_required
def update_coupon(coupon_id: str):
    coupon_id = parse_uuid(coupon_id, "coupon_id")
    return ok(coupons.update_coupon(coupon_id, coupon_payload(_body(), partial=True)))


@bp.delete("/coupons/<coupon_id>")
@login_required
def delete_coupon(coupon_id: str):
    coupons.deactivate_coupon(parse_uuid(coupon_id, "coupon_id"))
    return no_content()


@bp.get("/delivery-slots")
@login_required
def list_slots():
    date_from = parse_date(request.args.get("date_from")) if request.args.get("date_from") else None
    date_to = parse_date(request.args.get("date_to")) if request.args.get("date_to") else None
    is_blocked = None
    if request.args.get("is_blocked") in {"0", "1", "true", "false"}:
        is_blocked = parse_bool(request.args.get("is_blocked"))
    only_available = parse_bool(request.args.get("only_available"))
    items = slots.list_admin_slots(
        date_from=date_from,
        date_to=date_to,
        is_blocked=is_blocked,
        only_available=only_available,
    )
    return jsonify({"data": items, "meta": {"total": len(items)}}), 200


@bp.patch("/delivery-slots")
@login_required
def patch_slots():
    data = _body()
    slot_ids = data.get("slot_ids")
    if not isinstance(slot_ids, list) or not slot_ids:
        raise invalid("slot_ids", "Selecione ao menos um slot.")
    slot_ids = [parse_uuid(value, "slot_ids") for value in slot_ids]
    is_blocked = parse_bool(data.get("is_blocked"))
    reason = str(data.get("blocked_reason") or "").strip() or None
    if is_blocked and not reason:
        raise invalid("blocked_reason", "Informe o motivo do bloqueio.")
    return ok(slots.set_blocked(slot_ids, is_blocked, reason))
