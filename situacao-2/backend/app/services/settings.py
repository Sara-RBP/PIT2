"""Configurações da loja e horário de funcionamento."""

from __future__ import annotations

from ..db import fetch_all, fetch_one, get_db
from ..errors import ApiError
from ..utils import WEEKDAYS, iso, money, time_hm


def get_settings() -> dict:
    row = fetch_one("select * from public.store_settings where id = 1")
    if not row:
        raise ApiError("SERVICO_INDISPONIVEL", message="Configuração da loja não encontrada.")
    return row


def public_settings() -> dict:
    settings = get_settings()
    return {
        "store_name": settings["store_name"],
        "city": settings["city"],
        "state": settings["state"],
        "ibge_code": settings["ibge_code"],
        "delivery_fee_cents": settings["delivery_fee_cents"],
        "delivery_fee_formatted": money(settings["delivery_fee_cents"]),
        "delivery_estimated_minutes": settings["delivery_estimated_minutes"],
        "min_order_cents": settings["min_order_cents"],
        "order_expiration_minutes": settings["order_expiration_minutes"],
        "min_advance_hours": settings["min_advance_hours"],
        "max_advance_days": settings["max_advance_days"],
        "pix": {"key": settings["pix_key"], "holder": settings["pix_holder_name"]},
        "whatsapp": settings["whatsapp"],
        "business_hours": business_hours_public(),
    }


def admin_settings() -> dict:
    settings = get_settings()
    return {
        "store_name": settings["store_name"],
        "city": settings["city"],
        "state": settings["state"],
        "ibge_code": settings["ibge_code"],
        "delivery_fee_cents": settings["delivery_fee_cents"],
        "delivery_estimated_minutes": settings["delivery_estimated_minutes"],
        "pix_key": settings["pix_key"],
        "pix_holder_name": settings["pix_holder_name"],
        "whatsapp": settings["whatsapp"],
        "order_expiration_minutes": settings["order_expiration_minutes"],
        "min_advance_hours": settings["min_advance_hours"],
        "max_advance_days": settings["max_advance_days"],
        "min_order_cents": settings["min_order_cents"],
        "slot_interval_minutes": settings["slot_interval_minutes"],
        "updated_at": iso(settings["updated_at"]),
    }


def update_settings(payload: dict) -> dict:
    with get_db().transaction():
        with get_db().cursor() as cur:
            cur.execute(
                """
                update public.store_settings
                   set city = %(city)s,
                       state = %(state)s,
                       ibge_code = %(ibge_code)s,
                       delivery_fee_cents = %(delivery_fee_cents)s,
                       delivery_estimated_minutes = %(delivery_estimated_minutes)s,
                       order_expiration_minutes = %(order_expiration_minutes)s,
                       min_advance_hours = %(min_advance_hours)s,
                       max_advance_days = %(max_advance_days)s,
                       min_order_cents = %(min_order_cents)s,
                       whatsapp = %(whatsapp)s,
                       pix_key = %(pix_key)s,
                       pix_holder_name = %(pix_holder_name)s
                 where id = 1
             returning *
                """,
                payload,
            )
            row = cur.fetchone()
    if not row:
        raise ApiError("SERVICO_INDISPONIVEL", message="Configuração da loja não encontrada.")
    return admin_settings()


def business_hours_public() -> list[dict]:
    rows = fetch_all("select * from public.business_hours order by weekday")
    by_day = {row["weekday"]: row for row in rows}
    result = []
    for weekday in range(7):
        row = by_day.get(weekday)
        result.append(
            {
                "weekday": weekday,
                "label": WEEKDAYS[weekday],
                "is_open": bool(row and row["is_open"]),
                "open_time": time_hm(row["open_time"]) if row else None,
                "close_time": time_hm(row["close_time"]) if row else None,
            }
        )
    return result


def update_business_hours(hours: list[dict]) -> list[dict]:
    with get_db().transaction():
        with get_db().cursor() as cur:
            # Preserva bloqueios manuais futuros: a regeneração apaga apenas
            # slots sem pedido, então capturamos e reaplicamos os bloqueios.
            cur.execute(
                """
                select slot_date, start_time, blocked_reason
                  from public.delivery_slots
                 where is_blocked = true
                   and order_id is null
                   and slot_date >= (now() at time zone 'America/Sao_Paulo')::date
                """
            )
            blocked = cur.fetchall()
            for item in hours:
                cur.execute(
                    """
                    update public.business_hours
                       set is_open = %s, open_time = %s, close_time = %s
                     where weekday = %s
                    """,
                    (item["is_open"], item["open_time"], item["close_time"], item["weekday"]),
                )
            cur.execute(
                "select public.generate_delivery_slots((now() at time zone 'America/Sao_Paulo')::date, 30, true)"
            )
            for item in blocked:
                cur.execute(
                    """
                    update public.delivery_slots
                       set is_blocked = true,
                           blocked_reason = %s
                     where slot_date = %s
                       and start_time = %s
                       and order_id is null
                    """,
                    (item["blocked_reason"], item["slot_date"], item["start_time"]),
                )
    return business_hours_public()
