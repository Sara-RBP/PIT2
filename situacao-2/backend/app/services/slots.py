"""Geração, consulta e bloqueio de slots de entrega."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from ..db import fetch_all, fetch_one, get_db
from ..errors import ApiError
from ..utils import TZ, WEEKDAYS, now_sp, parse_date, time_hm
from .settings import get_settings


def ensure_slots(days: int = 30) -> None:
    fetch_one(
        "select public.generate_delivery_slots((now() at time zone 'America/Sao_Paulo')::date, %s, false)",
        [days],
    )


def list_public_slots(date_from: date | None = None, days: int = 7) -> tuple[list[dict], dict]:
    ensure_slots(30)
    start = date_from or now_sp().date()
    end = start + timedelta(days=days - 1)
    rows = fetch_all(
        """
        select slot_date, start_time, end_time, is_available, unavailable_reason
          from public.vw_delivery_slots_public
         where slot_date between %s and %s
         order by slot_date, start_time
        """,
        [start, end],
    )
    grouped: dict[date, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["slot_date"], []).append(row)
    result = []
    for day in sorted(grouped):
        slots = []
        for row in grouped[day]:
            slots.append(
                {
                    "start_time": time_hm(row["start_time"]),
                    "end_time": time_hm(row["end_time"]),
                    "available": bool(row["is_available"]),
                    "reason": row["unavailable_reason"],
                }
            )
        result.append(
            {
                "date": day.isoformat(),
                "weekday": day.isoweekday() % 7,
                "label": f"{WEEKDAYS[day.isoweekday() % 7]}, {day.strftime('%d/%m/%Y')}",
                "slots": slots,
            }
        )
    settings = get_settings()
    return result, {
        "min_advance_hours": settings["min_advance_hours"],
        "max_advance_days": settings["max_advance_days"],
        "slot_interval_minutes": settings["slot_interval_minutes"],
    }


def get_slot_for_update(slot_date: date, start_time: time) -> dict | None:
    return fetch_one(
        """
        select * from public.delivery_slots
         where slot_date = %s and start_time = %s
         for update
        """,
        [slot_date, start_time],
    )


def validate_slot(slot_date: date, start_time: time, settings: dict, *, lock: bool = False) -> dict:
    slot = get_slot_for_update(slot_date, start_time) if lock else fetch_one(
        "select * from public.delivery_slots where slot_date = %s and start_time = %s",
        [slot_date, start_time],
    )
    if not slot:
        raise ApiError("SLOT_INDISPONIVEL")
    if slot["is_blocked"] or slot["order_id"] is not None:
        raise ApiError("SLOT_INDISPONIVEL")
    slot_dt = datetime.combine(slot["slot_date"], slot["start_time"], tzinfo=TZ)
    now = now_sp()
    if slot_dt < now + timedelta(hours=settings["min_advance_hours"]):
        raise ApiError("SLOT_INDISPONIVEL")
    if slot_dt > now + timedelta(days=settings["max_advance_days"]):
        raise ApiError("SLOT_INDISPONIVEL")
    return slot


def list_admin_slots(
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    is_blocked: bool | None = None,
    only_available: bool = False,
) -> list[dict]:
    ensure_slots(30)
    start = date_from or now_sp().date()
    end = date_to or (start + timedelta(days=6))
    where = ["ds.slot_date between %s and %s"]
    params: list = [start, end]
    if is_blocked is not None:
        where.append("ds.is_blocked = %s")
        params.append(is_blocked)
    if only_available:
        where.append("ds.order_id is null and ds.is_blocked = false and (ds.slot_date + ds.start_time) >= (now() at time zone 'America/Sao_Paulo')")
    rows = fetch_all(
        """
        select ds.*, o.order_number
          from public.delivery_slots ds
          left join public.orders o on o.id = ds.order_id
         where """
        + " and ".join(where)
        + " order by ds.slot_date, ds.start_time",
        params,
    )
    now = now_sp()
    result = []
    for row in rows:
        slot_dt = datetime.combine(row["slot_date"], row["start_time"], tzinfo=TZ)
        available = not row["is_blocked"] and row["order_id"] is None and slot_dt >= now
        result.append(
            {
                "id": str(row["id"]),
                "date": row["slot_date"].isoformat(),
                "start_time": time_hm(row["start_time"]),
                "end_time": time_hm(row["end_time"]),
                "capacity": row["capacity"],
                "is_blocked": row["is_blocked"],
                "blocked_reason": row["blocked_reason"],
                "is_reserved": row["order_id"] is not None,
                "order_number": row["order_number"],
                "available": available,
            }
        )
    return result


def set_blocked(slot_ids: list[str], is_blocked: bool, reason: str | None) -> list[dict]:
    if not slot_ids:
        raise ApiError("DADOS_INVALIDOS", details=[{"field": "slot_ids", "message": "Selecione ao menos um slot."}])
    with get_db().transaction():
        with get_db().cursor() as cur:
            cur.execute("select * from public.delivery_slots where id = any(%s::uuid[]) for update", [slot_ids])
            rows = cur.fetchall()
            if len(rows) != len(set(slot_ids)):
                raise ApiError("DADOS_INVALIDOS", details=[{"field": "slot_ids", "message": "Slot não encontrado."}])
            if is_blocked and any(row["order_id"] for row in rows):
                raise ApiError("SLOT_INDISPONIVEL", message="Não é possível bloquear um slot com pedido ativo.")
            cur.execute(
                """
                update public.delivery_slots
                   set is_blocked = %s,
                       blocked_reason = case when %s then %s else null end
                 where id = any(%s::uuid[])
                """,
                [is_blocked, is_blocked, reason, slot_ids],
            )
    return list_admin_slots(date_from=min(row["slot_date"] for row in rows), date_to=max(row["slot_date"] for row in rows))
