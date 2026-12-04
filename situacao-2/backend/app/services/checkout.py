"""Preview e criação transacional do pedido."""

from __future__ import annotations

from datetime import datetime, timedelta

from psycopg.errors import UniqueViolation

from ..db import fetch_one, get_db
from ..errors import ApiError
from ..utils import TZ, money, now_sp, parse_date, parse_time
from .catalog import get_products_for_checkout
from .cep import validate_delivery_cep
from .coupons import reserve_coupon_use, validate_coupon
from .orders import get_order_items, serialize_created
from .settings import get_settings
from .slots import validate_slot


def _load_items(items: list[dict]) -> tuple[list[dict], int]:
    products = get_products_for_checkout(items)
    result = []
    subtotal = 0
    for item in items:
        product = products.get(item["product_id"])
        if not product or not product["is_active"]:
            raise ApiError("PRODUTO_INDISPONIVEL")
        available = int(product["available_quantity"])
        if available <= 0:
            raise ApiError("PRODUTO_INDISPONIVEL")
        if item["quantity"] > available:
            raise ApiError("ESTOQUE_INSUFICIENTE")
        line_total = product["price_cents"] * item["quantity"]
        subtotal += line_total
        result.append(
            {
                "product_id": str(product["id"]),
                "name": product["name"],
                "quantity": item["quantity"],
                "unit_price_cents": product["price_cents"],
                "unit_price_formatted": money(product["price_cents"]),
                "line_total_cents": line_total,
                "line_total_formatted": money(line_total),
                "available": True,
            }
        )
    return result, subtotal


def build_preview(payload: dict) -> dict:
    settings = get_settings()
    delivery = validate_delivery_cep(payload["cep"])
    items, subtotal = _load_items(payload["items"])
    if subtotal < settings["min_order_cents"]:
        raise ApiError("PEDIDO_MINIMO_NAO_ATINGIDO")
    coupon, discount = validate_coupon(payload.get("coupon_code"), subtotal)
    slot_date = parse_date(payload["delivery_date"])
    slot_time = parse_time(payload["delivery_start_time"])
    slot = validate_slot(slot_date, slot_time, settings)
    total = subtotal - discount + delivery["delivery_fee_cents"]
    return {
        "subtotal_cents": subtotal,
        "discount_cents": discount,
        "delivery_fee_cents": delivery["delivery_fee_cents"],
        "total_cents": total,
        "subtotal_formatted": money(subtotal),
        "discount_formatted": money(discount),
        "total_formatted": money(total),
        "delivery_estimated_minutes": delivery["delivery_estimated_minutes"],
        "delivery": {
            "cep": delivery["cep"],
            "ibge_code": delivery["ibge_code"],
            "city": delivery["city"],
            "state": delivery["state"],
            "street": payload["address"]["street"] or delivery["street"],
            "number": payload["address"]["number"],
            "complement": payload["address"]["complement"],
            "neighborhood": payload["address"]["neighborhood"] or delivery["neighborhood"],
            "fee_cents": delivery["delivery_fee_cents"],
            "fee_formatted": delivery["delivery_fee_formatted"],
            "estimated_minutes": delivery["delivery_estimated_minutes"],
        },
        "coupon": (
            {
                "code": coupon["code"],
                "type": coupon["type"],
                "value": float(coupon["value"]),
                "discount_cents": discount,
                "discount_formatted": money(discount),
            }
            if coupon
            else None
        ),
        "slot": {
            "date": slot["slot_date"].isoformat(),
            "start_time": slot["start_time"].strftime("%H:%M"),
            "end_time": slot["end_time"].strftime("%H:%M"),
        },
        "items": items,
        "pix": {
            "key": settings["pix_key"],
            "holder": settings["pix_holder_name"],
            "whatsapp": settings["whatsapp"],
        },
        "warnings": [],
    }


def create_order(payload: dict) -> dict:
    delivery = validate_delivery_cep(payload["cep"])
    slot_date = parse_date(payload["delivery_date"])
    slot_time = parse_time(payload["delivery_start_time"])
    try:
        with get_db().transaction():
            with get_db().cursor() as cur:
                cur.execute("select * from public.store_settings where id = 1 for update")
                settings = cur.fetchone()
                if not settings:
                    raise ApiError("SERVICO_INDISPONIVEL")
                cur.execute(
                    "select * from public.products where id = any(%s::uuid[]) order by id for update",
                    [[item["product_id"] for item in payload["items"]]],
                )
                products = {str(row["id"]): row for row in cur.fetchall()}
                items = []
                subtotal = 0
                for item in payload["items"]:
                    product = products.get(item["product_id"])
                    if not product or not product["is_active"]:
                        raise ApiError("PRODUTO_INDISPONIVEL")
                    available = int(product["available_quantity"])
                    if available <= 0:
                        raise ApiError("PRODUTO_INDISPONIVEL")
                    if item["quantity"] > available:
                        raise ApiError("ESTOQUE_INSUFICIENTE")
                    line_total = product["price_cents"] * item["quantity"]
                    subtotal += line_total
                    items.append(
                        {
                            "product": product,
                            "quantity": item["quantity"],
                            "unit_price_cents": product["price_cents"],
                            "line_total_cents": line_total,
                        }
                    )
                if subtotal < settings["min_order_cents"]:
                    raise ApiError("PEDIDO_MINIMO_NAO_ATINGIDO")

                coupon, discount = validate_coupon(payload.get("coupon_code"), subtotal, lock=True)
                slot = validate_slot(slot_date, slot_time, settings, lock=True)
                total = subtotal - discount + delivery["delivery_fee_cents"]

                cur.execute(
                    """
                    insert into public.orders (
                      customer_name, customer_email, customer_phone,
                      delivery_cep, delivery_street, delivery_number, delivery_complement,
                      delivery_neighborhood, delivery_city, delivery_state, delivery_ibge_code,
                      delivery_fee_cents, delivery_estimated_minutes,
                      delivery_date, delivery_start_time, delivery_end_time,
                      subtotal_cents, discount_cents, total_cents,
                      coupon_id, coupon_code, payment_method, payment_status, status,
                      expires_at
                    ) values (
                      %(customer_name)s, %(customer_email)s, %(customer_phone)s,
                      %(delivery_cep)s, %(delivery_street)s, %(delivery_number)s, %(delivery_complement)s,
                      %(delivery_neighborhood)s, %(delivery_city)s, %(delivery_state)s, %(delivery_ibge_code)s,
                      %(delivery_fee_cents)s, %(delivery_estimated_minutes)s,
                      %(delivery_date)s, %(delivery_start_time)s, %(delivery_end_time)s,
                      %(subtotal_cents)s, %(discount_cents)s, %(total_cents)s,
                      %(coupon_id)s, %(coupon_code)s, 'pix', 'pendente', 'aguardando_pagamento',
                      now() + make_interval(mins => %(expiration_minutes)s)
                    )
                    returning *
                    """,
                    {
                        "customer_name": payload["customer"]["name"],
                        "customer_email": payload["customer"]["email"],
                        "customer_phone": payload["customer"]["phone"],
                        "delivery_cep": delivery["cep"],
                        "delivery_street": payload["address"]["street"] or delivery["street"],
                        "delivery_number": payload["address"]["number"],
                        "delivery_complement": payload["address"]["complement"],
                        "delivery_neighborhood": payload["address"]["neighborhood"] or delivery["neighborhood"],
                        "delivery_city": delivery["city"],
                        "delivery_state": delivery["state"],
                        "delivery_ibge_code": delivery["ibge_code"],
                        "delivery_fee_cents": delivery["delivery_fee_cents"],
                        "delivery_estimated_minutes": delivery["delivery_estimated_minutes"],
                        "delivery_date": slot["slot_date"],
                        "delivery_start_time": slot["start_time"],
                        "delivery_end_time": slot["end_time"],
                        "subtotal_cents": subtotal,
                        "discount_cents": discount,
                        "total_cents": total,
                        "coupon_id": str(coupon["id"]) if coupon else None,
                        "coupon_code": coupon["code"] if coupon else None,
                        "expiration_minutes": settings["order_expiration_minutes"],
                    },
                )
                order = cur.fetchone()
                order_id = str(order["id"])

                for item in items:
                    product = item["product"]
                    cur.execute(
                        """
                        insert into public.order_items
                          (order_id, product_id, product_name, unit_price_cents, quantity)
                        values (%s, %s, %s, %s, %s)
                        """,
                        (order_id, product["id"], product["name"], item["unit_price_cents"], item["quantity"]),
                    )
                    cur.execute(
                        """
                        update public.products
                           set reserved_quantity = reserved_quantity + %s
                         where id = %s
                        returning stock_quantity
                        """,
                        (item["quantity"], product["id"]),
                    )
                    updated_product = cur.fetchone()
                    cur.execute(
                        """
                        insert into public.inventory_movements
                          (product_id, order_id, movement_type, quantity, stock_after, note)
                        values (%s, %s, 'reserva', %s, %s, 'Reserva na criação do pedido')
                        """,
                        (product["id"], order_id, item["quantity"], updated_product["stock_quantity"]),
                    )
                if coupon:
                    reserve_coupon_use(str(coupon["id"]))
                cur.execute(
                    "update public.delivery_slots set order_id = %s where id = %s",
                    (order_id, slot["id"]),
                )
                cur.execute(
                    """
                    insert into public.order_status_history
                      (order_id, from_status, to_status, changed_by_type, note)
                    values (%s, null, 'aguardando_pagamento', 'cliente', 'Pedido criado no checkout.')
                    """,
                    [order_id],
                )
                cur.execute("select * from public.orders where id = %s", [order_id])
                order = cur.fetchone()
    except UniqueViolation as exc:
        constraint = getattr(exc.diag, "constraint_name", "") or ""
        if "slot" in constraint:
            raise ApiError("SLOT_INDISPONIVEL")
        raise
    return serialize_created(order, get_order_items(order_id), settings)
