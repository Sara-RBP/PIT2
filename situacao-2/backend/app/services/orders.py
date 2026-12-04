"""Pedidos, histórico, pagamento PIX e expiração."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import psycopg
from psycopg.errors import UniqueViolation

from ..db import fetch_all, fetch_one, get_db
from ..errors import ApiError, invalid
from ..utils import (
    CANCEL_LABELS,
    MOVEMENT_LABELS,
    PAYMENT_LABELS,
    STATUS_LABELS,
    TZ,
    iso,
    money,
    now_sp,
    time_hm,
)
from .coupons import release_coupon_use
from .settings import get_settings

NEXT_STATUS = {
    "aguardando_pagamento": {"pago", "cancelado"},
    "pago": {"em_preparo", "cancelado"},
    "em_preparo": {"pronto_para_entrega", "cancelado"},
    "pronto_para_entrega": {"saiu_para_entrega", "cancelado"},
    "saiu_para_entrega": {"entregue"},
    "entregue": set(),
    "cancelado": set(),
}


def status_label(status: str | None) -> str | None:
    return STATUS_LABELS.get(status, status)


def payment_label(status: str | None) -> str | None:
    return PAYMENT_LABELS.get(status, status)


def get_order_row(order_id: str, *, lock: bool = False) -> dict | None:
    sql = "select * from public.orders where id = %s"
    if lock:
        sql += " for update"
    return fetch_one(sql, [order_id])


def get_order_items(order_id: str) -> list[dict]:
    return fetch_all("select * from public.order_items where order_id = %s order by created_at, id", [order_id])


def get_history(order_id: str) -> list[dict]:
    return fetch_all(
        "select * from public.order_status_history where order_id = %s order by created_at, id",
        [order_id],
    )


def serialize_items(items: list[dict]) -> list[dict]:
    return [
        {
            "product_id": str(item["product_id"]) if item["product_id"] else None,
            "name": item["product_name"],
            "quantity": item["quantity"],
            "unit_price_cents": item["unit_price_cents"],
            "unit_price_formatted": money(item["unit_price_cents"]),
            "line_total_cents": item["line_total_cents"],
            "line_total_formatted": money(item["line_total_cents"]),
        }
        for item in items
    ]


def serialize_created(order: dict, items: list[dict], settings: dict) -> dict:
    amount = order["total_cents"]
    return {
        "id": str(order["id"]),
        "order_number": order["order_number"],
        "status": order["status"],
        "status_label": status_label(order["status"]),
        "payment_status": order["payment_status"],
        "payment_status_label": payment_label(order["payment_status"]),
        "subtotal_cents": order["subtotal_cents"],
        "discount_cents": order["discount_cents"],
        "delivery_fee_cents": order["delivery_fee_cents"],
        "total_cents": amount,
        "total_formatted": money(amount),
        "expires_at": iso(order["expires_at"]),
        "created_at": iso(order["created_at"]),
        "delivery": {
            "cep": order["delivery_cep"],
            "ibge_code": order["delivery_ibge_code"],
            "city": order["delivery_city"],
            "state": order["delivery_state"],
            "street": order["delivery_street"],
            "number": order["delivery_number"],
            "complement": order["delivery_complement"],
            "neighborhood": order["delivery_neighborhood"],
            "fee_cents": order["delivery_fee_cents"],
            "fee_formatted": money(order["delivery_fee_cents"]),
            "estimated_minutes": order["delivery_estimated_minutes"],
            "date": order["delivery_date"].isoformat(),
            "start_time": time_hm(order["delivery_start_time"]),
            "end_time": time_hm(order["delivery_end_time"]),
        },
        "items": serialize_items(items),
        "pix": {
            "key": settings["pix_key"],
            "holder": settings["pix_holder_name"],
            "amount_cents": amount,
            "amount_formatted": money(amount),
            "whatsapp": settings["whatsapp"],
            "instructions": (
                "Faça o PIX para a chave acima e envie o comprovante pelo WhatsApp. "
                f"Seu pedido expira em {settings['order_expiration_minutes']} minutos."
            ),
        },
    }


def serialize_public(order: dict, items: list[dict], history: list[dict]) -> dict:
    return {
        "order_number": order["order_number"],
        "status": order["status"],
        "status_label": status_label(order["status"]),
        "payment_status": order["payment_status"],
        "payment_status_label": payment_label(order["payment_status"]),
        "created_at": iso(order["created_at"]),
        "delivery": {
            "date": order["delivery_date"].isoformat(),
            "start_time": time_hm(order["delivery_start_time"]),
            "end_time": time_hm(order["delivery_end_time"]),
            "city": order["delivery_city"],
            "state": order["delivery_state"],
        },
        "total_cents": order["total_cents"],
        "total_formatted": money(order["total_cents"]),
        "items": [{"name": item["product_name"], "quantity": item["quantity"]} for item in items],
        "history": [
            {
                "from_status": row["from_status"],
                "to_status": row["to_status"],
                "to_status_label": status_label(row["to_status"]),
                "created_at": iso(row["created_at"]),
                "note": row["note"],
            }
            for row in history
        ],
    }


def serialize_admin_summary(order: dict) -> dict:
    return {
        "id": str(order["id"]),
        "order_number": order["order_number"],
        "customer_name": order["customer_name"],
        "customer_email": order["customer_email"],
        "customer_phone": order["customer_phone"],
        "status": order["status"],
        "status_label": status_label(order["status"]),
        "payment_status": order["payment_status"],
        "payment_status_label": payment_label(order["payment_status"]),
        "total_cents": order["total_cents"],
        "total_formatted": money(order["total_cents"]),
        "delivery_date": order["delivery_date"].isoformat(),
        "delivery_start_time": time_hm(order["delivery_start_time"]),
        "delivery_end_time": time_hm(order["delivery_end_time"]),
        "created_at": iso(order["created_at"]),
        "expires_at": iso(order["expires_at"]),
    }


def serialize_admin_detail(order: dict) -> dict:
    items = get_order_items(str(order["id"]))
    history = get_history(str(order["id"]))
    movements = fetch_all(
        "select * from public.inventory_movements where order_id = %s order by created_at",
        [order["id"]],
    )
    data = serialize_admin_summary(order)
    data.update(
        {
            "customer": {
                "name": order["customer_name"],
                "email": order["customer_email"],
                "phone": order["customer_phone"],
            },
            "address": {
                "cep": order["delivery_cep"],
                "street": order["delivery_street"],
                "number": order["delivery_number"],
                "complement": order["delivery_complement"],
                "neighborhood": order["delivery_neighborhood"],
                "city": order["delivery_city"],
                "state": order["delivery_state"],
                "ibge_code": order["delivery_ibge_code"],
            },
            "delivery": {
                "date": order["delivery_date"].isoformat(),
                "start_time": time_hm(order["delivery_start_time"]),
                "end_time": time_hm(order["delivery_end_time"]),
                "fee_cents": order["delivery_fee_cents"],
                "fee_formatted": money(order["delivery_fee_cents"]),
                "estimated_minutes": order["delivery_estimated_minutes"],
            },
            "subtotal_cents": order["subtotal_cents"],
            "discount_cents": order["discount_cents"],
            "delivery_fee_cents": order["delivery_fee_cents"],
            "coupon_code": order["coupon_code"],
            "payment_method": order["payment_method"],
            "payment_confirmed_at": iso(order["payment_confirmed_at"]),
            "canceled_at": iso(order["canceled_at"]),
            "cancel_reason": order["cancel_reason"],
            "cancel_reason_label": CANCEL_LABELS.get(order["cancel_reason"], order["cancel_reason"]),
            "delivered_at": iso(order["delivered_at"]),
            "items": serialize_items(items),
            "history": [
                {
                    "from_status": row["from_status"],
                    "from_status_label": status_label(row["from_status"]),
                    "to_status": row["to_status"],
                    "to_status_label": status_label(row["to_status"]),
                    "changed_by_type": row["changed_by_type"],
                    "note": row["note"],
                    "created_at": iso(row["created_at"]),
                }
                for row in history
            ],
            "inventory_movements": [
                {
                    "movement_type": row["movement_type"],
                    "movement_label": MOVEMENT_LABELS.get(row["movement_type"], row["movement_type"]),
                    "quantity": row["quantity"],
                    "stock_after": row["stock_after"],
                    "created_at": iso(row["created_at"]),
                }
                for row in movements
            ],
        }
    )
    return data


def list_admin_orders(
    *,
    status: str | None = None,
    date_from=None,
    date_to=None,
    q: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[dict], int]:
    where = []
    params: list[Any] = []
    if status:
        where.append("status = %s")
        params.append(status)
    if date_from:
        where.append("delivery_date >= %s")
        params.append(date_from)
    if date_to:
        where.append("delivery_date <= %s")
        params.append(date_to)
    if q:
        where.append("(cast(order_number as text) like %s or lower(customer_name) like %s or lower(customer_email) like %s)")
        like = f"%{q.lower()}%"
        params.extend([f"%{q}%", like, like])
    clause = (" where " + " and ".join(where)) if where else ""
    count = fetch_one(f"select count(*)::int as total from public.orders{clause}", params)
    rows = fetch_all(
        f"select * from public.orders{clause} order by created_at desc limit %s offset %s",
        [*params, per_page, (page - 1) * per_page],
    )
    return [serialize_admin_summary(row) for row in rows], int(count["total"] if count else 0)


def lookup_order(order_number: int, email: str) -> dict:
    expire_pending_orders()
    row = fetch_one(
        "select * from public.orders where order_number = %s and lower(customer_email) = %s",
        [order_number, email.lower().strip()],
    )
    if not row:
        raise ApiError("PEDIDO_NAO_ENCONTRADO")
    return serialize_public(row, get_order_items(str(row["id"])), get_history(str(row["id"])))


def _record_history(
    cur,
    order_id: str,
    from_status: str | None,
    to_status: str,
    actor: str,
    admin_id: str | None,
    note: str | None,
) -> None:
    cur.execute(
        """
        insert into public.order_status_history
          (order_id, from_status, to_status, changed_by_type, admin_user_id, note)
        values (%s, %s, %s, %s, %s, %s)
        """,
        (order_id, from_status, to_status, actor, admin_id, note),
    )


def confirm_payment(order_id: str, admin_id: str, note: str | None = None) -> dict:
    expired = False
    updated = None
    with get_db().transaction():
        with get_db().cursor() as cur:
            cur.execute("select * from public.orders where id = %s for update", [order_id])
            order = cur.fetchone()
            if not order:
                raise ApiError("PEDIDO_NAO_ENCONTRADO")
            if order["status"] == "cancelado":
                raise ApiError("TRANSICAO_INVALIDA")
            if order["status"] != "aguardando_pagamento":
                raise ApiError("TRANSICAO_INVALIDA")
            if order["expires_at"] < now_sp():
                # Cancela dentro da transação e só levanta o erro depois do
                # commit; assim a liberação de estoque/slot/cupom não é perdida.
                _cancel_locked(cur, order, "expirado", "sistema", None, "Pedido expirado antes da confirmação.")
                expired = True
            else:
                items = get_order_items(order_id)
                for item in items:
                    cur.execute(
                        """
                        update public.products
                           set stock_quantity = stock_quantity - %s,
                               reserved_quantity = reserved_quantity - %s
                         where id = %s
                           and reserved_quantity >= %s
                        returning stock_quantity
                        """,
                        (item["quantity"], item["quantity"], item["product_id"], item["quantity"]),
                    )
                    product = cur.fetchone()
                    if not product:
                        raise ApiError("ESTOQUE_INSUFICIENTE")
                    cur.execute(
                        """
                        insert into public.inventory_movements
                          (product_id, order_id, movement_type, quantity, stock_after, admin_user_id, note)
                        values (%s, %s, 'venda', %s, %s, %s, %s)
                        """,
                        (item["product_id"], order_id, item["quantity"], product["stock_quantity"], admin_id, note),
                    )
                cur.execute(
                    """
                    update public.orders
                       set status = 'pago',
                           payment_status = 'aprovado',
                           payment_confirmed_at = now()
                     where id = %s
                     returning *
                    """,
                    [order_id],
                )
                updated = cur.fetchone()
                _record_history(cur, order_id, "aguardando_pagamento", "pago", "administrador", admin_id, note)
    if expired:
        raise ApiError("PEDIDO_EXPIRADO")
    return {
        "id": str(updated["id"]),
        "status": updated["status"],
        "status_label": status_label(updated["status"]),
        "payment_status": updated["payment_status"],
        "payment_status_label": payment_label(updated["payment_status"]),
        "payment_confirmed_at": iso(updated["payment_confirmed_at"]),
    }


def change_status(order_id: str, target: str, admin_id: str, note: str | None = None) -> dict:
    if target not in {"em_preparo", "pronto_para_entrega", "saiu_para_entrega", "entregue"}:
        raise invalid("status", "Status de destino inválido.")
    with get_db().transaction():
        with get_db().cursor() as cur:
            cur.execute("select * from public.orders where id = %s for update", [order_id])
            order = cur.fetchone()
            if not order:
                raise ApiError("PEDIDO_NAO_ENCONTRADO")
            if target not in NEXT_STATUS.get(order["status"], set()):
                raise ApiError("TRANSICAO_INVALIDA")
            delivered_at = "now()" if target == "entregue" else "null"
            cur.execute(
                f"update public.orders set status = %s, delivered_at = {delivered_at} where id = %s returning *",
                [target, order_id],
            )
            updated = cur.fetchone()
            _record_history(cur, order_id, order["status"], target, "administrador", admin_id, note)
    return {
        "id": str(updated["id"]),
        "status": updated["status"],
        "status_label": status_label(updated["status"]),
        "payment_status": updated["payment_status"],
        "payment_status_label": payment_label(updated["payment_status"]),
        "delivered_at": iso(updated["delivered_at"]),
    }


def _cancel_locked(cur, order: dict, reason: str, actor: str, admin_id: str | None, note: str | None) -> dict:
    order_id = str(order["id"])
    if order["status"] in {"saiu_para_entrega", "entregue", "cancelado"}:
        raise ApiError("TRANSICAO_INVALIDA")
    items = get_order_items(order_id)
    if order["payment_status"] == "pendente":
        for item in items:
            cur.execute(
                "update public.products set reserved_quantity = greatest(reserved_quantity - %s, 0) where id = %s returning stock_quantity",
                (item["quantity"], item["product_id"]),
            )
            product = cur.fetchone()
            if product:
                cur.execute(
                    """
                    insert into public.inventory_movements
                      (product_id, order_id, movement_type, quantity, stock_after, admin_user_id, note)
                    values (%s, %s, 'liberacao_reserva', %s, %s, %s, %s)
                    """,
                    (item["product_id"], order_id, item["quantity"], product["stock_quantity"], admin_id, note),
                )
        payment_status = "cancelado"
    else:
        for item in items:
            cur.execute(
                "update public.products set stock_quantity = stock_quantity + %s where id = %s returning stock_quantity",
                (item["quantity"], item["product_id"]),
            )
            product = cur.fetchone()
            if product:
                cur.execute(
                    """
                    insert into public.inventory_movements
                      (product_id, order_id, movement_type, quantity, stock_after, admin_user_id, note)
                    values (%s, %s, 'devolucao', %s, %s, %s, %s)
                    """,
                    (item["product_id"], order_id, item["quantity"], product["stock_quantity"], admin_id, note),
                )
        payment_status = "reembolsado"
    cur.execute(
        "update public.delivery_slots set order_id = null where order_id = %s",
        [order_id],
    )
    if order["coupon_id"]:
        release_coupon_use(str(order["coupon_id"]))
    cur.execute(
        """
        update public.orders
           set status = 'cancelado',
               payment_status = %s,
               cancel_reason = %s,
               canceled_at = now()
         where id = %s
         returning *
        """,
        (payment_status, reason, order_id),
    )
    updated = cur.fetchone()
    _record_history(cur, order_id, order["status"], "cancelado", actor, admin_id, note)
    return updated


def cancel_order(order_id: str, reason: str, admin_id: str, note: str | None = None) -> dict:
    if reason != "cancelado_pelo_admin":
        raise invalid("reason", "Motivo de cancelamento inválido.")
    with get_db().transaction():
        with get_db().cursor() as cur:
            cur.execute("select * from public.orders where id = %s for update", [order_id])
            order = cur.fetchone()
            if not order:
                raise ApiError("PEDIDO_NAO_ENCONTRADO")
            updated = _cancel_locked(cur, order, reason, "administrador", admin_id, note)
    return {
        "id": str(updated["id"]),
        "status": updated["status"],
        "status_label": status_label(updated["status"]),
        "payment_status": updated["payment_status"],
        "payment_status_label": payment_label(updated["payment_status"]),
        "cancel_reason": updated["cancel_reason"],
        "cancel_reason_label": CANCEL_LABELS.get(updated["cancel_reason"], updated["cancel_reason"]),
    }


def expire_pending_orders() -> int:
    expired = 0
    with get_db().transaction():
        with get_db().cursor() as cur:
            cur.execute(
                """
                select * from public.orders
                 where status = 'aguardando_pagamento'
                   and expires_at <= now()
                 for update skip locked
                """
            )
            orders = cur.fetchall()
            for order in orders:
                try:
                    _cancel_locked(cur, order, "expirado", "sistema", None, "Pedido expirado automaticamente.")
                    expired += 1
                except ApiError:
                    continue
    return expired


def get_dashboard() -> dict:
    expire_pending_orders()
    settings = get_settings()
    today = "(now() at time zone 'America/Sao_Paulo')::date"
    counts = fetch_one(
        f"""
        select
          count(*) filter (where (created_at at time zone 'America/Sao_Paulo')::date = {today})::int as orders_today,
          count(*) filter (where status = 'aguardando_pagamento')::int as orders_pending_payment,
          count(*) filter (where status in ('pago','em_preparo','pronto_para_entrega','saiu_para_entrega'))::int as orders_in_progress,
          count(*) filter (where status = 'entregue' and (delivered_at at time zone 'America/Sao_Paulo')::date = {today})::int as orders_delivered_today,
          coalesce(sum(total_cents) filter (where payment_status = 'aprovado' and (payment_confirmed_at at time zone 'America/Sao_Paulo')::date = {today}), 0)::int as revenue_today_cents
          from public.orders
        """
    )
    sold_out = fetch_one("select count(*)::int as total from public.products where is_active and available_quantity <= 0")
    next_slots = fetch_all(
        """
        select slot_date, start_time, end_time
          from public.vw_delivery_slots_public
         where is_available
         order by slot_date, start_time
         limit 5
        """
    )
    warning = None
    if (
        "exemplo" in settings["pix_key"].lower()
        or "[" in settings["pix_holder_name"]
        or settings["whatsapp"] == "5541999999999"
    ):
        warning = "Configure os dados reais de PIX e WhatsApp antes de publicar."
    return {
        "orders_today": counts["orders_today"],
        "orders_pending_payment": counts["orders_pending_payment"],
        "orders_in_progress": counts["orders_in_progress"],
        "orders_delivered_today": counts["orders_delivered_today"],
        "products_sold_out": sold_out["total"],
        "revenue_today_cents": counts["revenue_today_cents"],
        "revenue_today_formatted": money(counts["revenue_today_cents"]),
        "config_warning": warning,
        "next_slots": [
            {
                "date": row["slot_date"].isoformat(),
                "start_time": time_hm(row["start_time"]),
                "end_time": time_hm(row["end_time"]),
                "available": True,
            }
            for row in next_slots
        ],
    }
