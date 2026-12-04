"""Cupons de desconto."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import psycopg
from psycopg.errors import UniqueViolation

from ..db import fetch_all, fetch_one, get_db
from ..errors import ApiError, invalid
from ..utils import COUPON_TYPE_LABELS, iso, now_sp


def serialize_coupon(row: dict) -> dict:
    return {
        "id": str(row["id"]),
        "code": row["code"],
        "type": row["type"],
        "type_label": COUPON_TYPE_LABELS.get(row["type"], row["type"]),
        "value": float(row["value"]),
        "min_order_cents": row["min_order_cents"],
        "max_uses": row["max_uses"],
        "used_count": row["used_count"],
        "starts_at": iso(row["starts_at"]),
        "expires_at": iso(row["expires_at"]),
        "is_active": row["is_active"],
    }


def list_coupons() -> list[dict]:
    rows = fetch_all("select * from public.coupons order by created_at desc")
    return [serialize_coupon(row) for row in rows]


def get_coupon_row(code: str, *, lock: bool = False) -> dict | None:
    sql = "select * from public.coupons where code = %s"
    if lock:
        sql += " for update"
    return fetch_one(sql, [code])


def validate_coupon(code: str | None, subtotal_cents: int, *, lock: bool = False) -> tuple[dict | None, int]:
    if not code:
        return None, 0
    coupon = get_coupon_row(code, lock=lock)
    now = now_sp()
    if not coupon or not coupon["is_active"]:
        raise ApiError("CUPOM_INVALIDO")
    if coupon["starts_at"] and coupon["starts_at"] > now:
        raise ApiError("CUPOM_INVALIDO")
    if coupon["expires_at"] and coupon["expires_at"] < now:
        raise ApiError("CUPOM_INVALIDO")
    if subtotal_cents < coupon["min_order_cents"]:
        raise ApiError("CUPOM_INVALIDO")
    if coupon["max_uses"] is not None and coupon["used_count"] >= coupon["max_uses"]:
        raise ApiError("CUPOM_ESGOTADO")
    if coupon["type"] == "percentual":
        discount = int(
            (Decimal(subtotal_cents) * Decimal(coupon["value"]) / Decimal(100)).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
    else:
        discount = int((Decimal(coupon["value"]) * Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    discount = max(0, min(discount, subtotal_cents))
    return coupon, discount


def create_coupon(data: dict) -> dict:
    try:
        row = fetch_one(
            """
            insert into public.coupons
              (code, type, value, min_order_cents, max_uses, starts_at, expires_at, is_active)
            values (%s, %s, %s, %s, %s, %s, %s, %s)
            returning *
            """,
            [
                data["code"],
                data["type"],
                data["value"],
                data["min_order_cents"],
                data["max_uses"],
                data["starts_at"],
                data["expires_at"],
                data["is_active"],
            ],
        )
    except UniqueViolation:
        raise invalid("code", "Já existe um cupom com este código.")
    return serialize_coupon(row)


def update_coupon(coupon_id: str, data: dict) -> dict:
    fields = []
    values = []
    for column in ("code", "type", "value", "min_order_cents", "max_uses", "starts_at", "expires_at", "is_active"):
        if column in data:
            fields.append(f"{column} = %s")
            values.append(data[column])
    if not fields:
        row = fetch_one("select * from public.coupons where id = %s", [coupon_id])
    else:
        try:
            row = fetch_one(
                f"update public.coupons set {', '.join(fields)} where id = %s returning *",
                [*values, coupon_id],
            )
        except UniqueViolation:
            raise invalid("code", "Já existe um cupom com este código.")
    if not row:
        raise ApiError("NAO_ENCONTRADO", message="Cupom não encontrado.")
    return serialize_coupon(row)


def deactivate_coupon(coupon_id: str) -> None:
    row = fetch_one("update public.coupons set is_active = false where id = %s returning id", [coupon_id])
    if not row:
        raise ApiError("NAO_ENCONTRADO", message="Cupom não encontrado.")


def reserve_coupon_use(coupon_id: str) -> None:
    row = fetch_one(
        """
        update public.coupons
           set used_count = used_count + 1
         where id = %s
           and (max_uses is null or used_count < max_uses)
        returning id
        """,
        [coupon_id],
    )
    if not row:
        raise ApiError("CUPOM_ESGOTADO")


def release_coupon_use(coupon_id: str) -> None:
    fetch_one(
        "update public.coupons set used_count = greatest(used_count - 1, 0) where id = %s returning id",
        [coupon_id],
    )
