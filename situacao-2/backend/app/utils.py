"""Funções utilitárias de formatação, validação e tempo."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from .errors import invalid

TZ = ZoneInfo("America/Sao_Paulo")
WEEKDAYS = [
    "Domingo",
    "Segunda-feira",
    "Terça-feira",
    "Quarta-feira",
    "Quinta-feira",
    "Sexta-feira",
    "Sábado",
]
STATUS_LABELS = {
    "aguardando_pagamento": "Aguardando pagamento",
    "pago": "Pagamento confirmado",
    "em_preparo": "Em preparo",
    "pronto_para_entrega": "Pronto para entrega",
    "saiu_para_entrega": "Saiu para entrega",
    "entregue": "Entregue",
    "cancelado": "Cancelado",
}
PAYMENT_LABELS = {
    "pendente": "Pendente",
    "aprovado": "Aprovado",
    "cancelado": "Cancelado",
    "reembolsado": "Reembolsado",
}
COUPON_TYPE_LABELS = {"percentual": "Percentual", "valor_fixo": "Valor fixo"}
CANCEL_LABELS = {"expirado": "Expirado", "cancelado_pelo_admin": "Cancelado pelo administrador"}
MOVEMENT_LABELS = {
    "reserva": "Reserva",
    "venda": "Venda",
    "liberacao_reserva": "Liberação de reserva",
    "reposicao": "Reposição",
    "ajuste": "Ajuste",
    "devolucao": "Devolução",
}


def now_sp() -> datetime:
    return datetime.now(TZ)


def today_sp() -> date:
    return now_sp().date()


def money(cents: int | None) -> str:
    value = (cents or 0) / 100
    text = f"{value:,.2f}"
    return "R$ " + text.replace(",", "X").replace(".", ",").replace("X", ".")


def decimal_money(value: Decimal | float | int) -> str:
    return money(int(round(float(value) * 100)))


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ).isoformat(timespec="seconds")


def date_iso(value: date | None) -> str | None:
    return value.isoformat() if value else None


def time_hm(value: time | None) -> str | None:
    return value.strftime("%H:%M") if value else None


def normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "")
    return "".join(ch for ch in text if not unicodedata.combining(ch)).lower().strip()


def slugify(value: str) -> str:
    text = normalize_text(value)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:140].strip("-")


def normalize_cep(value: Any) -> str:
    digits = re.sub(r"\D", "", str(value or ""))
    if len(digits) != 8:
        raise invalid("cep", "Informe um CEP válido com 8 dígitos.", "CEP_INVALIDO")
    return digits


def normalize_phone(value: Any) -> str:
    digits = re.sub(r"\D", "", str(value or ""))
    if len(digits) < 10 or len(digits) > 15:
        raise invalid("customer.phone", "Informe um telefone com DDD, somente números.")
    return digits


def valid_email(value: Any) -> str:
    email = str(value or "").strip().lower()
    if not re.match(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$", email):
        raise invalid("customer.email", "Informe um e-mail válido.")
    return email


def parse_date(value: Any, field: str = "delivery_date") -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise invalid(field, "Informe uma data no formato AAAA-MM-DD.")


def parse_time(value: Any, field: str = "delivery_start_time") -> time:
    text = str(value or "").strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", text):
        raise invalid(field, "Informe um horário no formato HH:MM.")
    hour, minute = text.split(":")
    return time(int(hour), int(minute))


def parse_datetime(value: Any, field: str = "data") -> datetime:
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value or "").strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            raise invalid(field, "Informe uma data e hora válidas.")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


def require_str(data: dict, field: str, *, label: str | None = None, max_len: int | None = None, min_len: int = 1) -> str:
    value = data.get(field)
    if not isinstance(value, str):
        raise invalid(field, f"Informe {label or field}.")
    value = value.strip()
    if len(value) < min_len:
        raise invalid(field, f"Informe {label or field}.")
    if max_len and len(value) > max_len:
        raise invalid(field, f"{label or field} deve ter no máximo {max_len} caracteres.")
    return value


def parse_int(value: Any, field: str, *, minimum: int | None = None, maximum: int | None = None) -> int:
    if isinstance(value, bool):
        raise invalid(field, "Informe um número inteiro.")
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise invalid(field, "Informe um número inteiro.")
    if minimum is not None and number < minimum:
        raise invalid(field, f"O valor mínimo é {minimum}.")
    if maximum is not None and number > maximum:
        raise invalid(field, f"O valor máximo é {maximum}.")
    return number


def parse_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).lower() in {"1", "true", "sim", "yes", "on"}


def parse_uuid(value: Any, field: str) -> str:
    try:
        return str(UUID(str(value)))
    except (TypeError, ValueError):
        raise invalid(field, "Identificador inválido.")


def safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default
