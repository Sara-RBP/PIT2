"""Validação dos corpos de requisição."""

from __future__ import annotations

import re
from datetime import time
from typing import Any

from .errors import invalid
from .utils import (
    normalize_cep,
    normalize_phone,
    parse_bool,
    parse_datetime,
    parse_int,
    parse_time,
    parse_uuid,
    require_str,
    valid_email,
)

MAX_ITEMS = 30
MAX_QUANTITY = 50


def customer_payload(data: dict) -> dict:
    customer = data.get("customer")
    if not isinstance(customer, dict):
        raise invalid("customer", "Informe os dados do cliente.")
    return {
        "name": require_str(customer, "name", label="o nome", max_len=120),
        "email": valid_email(customer.get("email")),
        "phone": normalize_phone(customer.get("phone")),
    }


def address_payload(data: dict) -> dict:
    address = data.get("address")
    if not isinstance(address, dict):
        raise invalid("address", "Informe o endereço de entrega.")
    return {
        "street": require_str(address, "street", label="o logradouro", max_len=160),
        "number": require_str(address, "number", label="o número", max_len=20),
        "complement": (str(address.get("complement") or "").strip() or None),
        "neighborhood": require_str(address, "neighborhood", label="o bairro", max_len=80),
    }


def items_payload(data: dict) -> list[dict]:
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise invalid("items", "Adicione ao menos um produto ao pedido.")
    if len(items) > MAX_ITEMS:
        raise invalid("items", f"O pedido aceita no máximo {MAX_ITEMS} itens distintos.")
    normalized: dict[str, int] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise invalid(f"items[{index}]", "Item inválido.")
        product_id = parse_uuid(item.get("product_id"), f"items[{index}].product_id")
        quantity = parse_int(item.get("quantity"), f"items[{index}].quantity", minimum=1, maximum=MAX_QUANTITY)
        normalized[product_id] = normalized.get(product_id, 0) + quantity
    if len(normalized) > MAX_ITEMS:
        raise invalid("items", f"O pedido aceita no máximo {MAX_ITEMS} itens distintos.")
    return [{"product_id": pid, "quantity": qty} for pid, qty in normalized.items()]


def checkout_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise invalid("body", "Envie um objeto JSON.")
    cep = normalize_cep(data.get("cep"))
    payment_method = str(data.get("payment_method") or "pix").lower()
    if payment_method != "pix":
        raise invalid("payment_method", "A única forma de pagamento disponível é PIX.")
    coupon = data.get("coupon_code")
    if coupon is not None:
        coupon = str(coupon).strip().upper() or None
    return {
        "cep": cep,
        "customer": customer_payload(data),
        "address": address_payload(data),
        "items": items_payload(data),
        "coupon_code": coupon,
        "delivery_date": data.get("delivery_date"),
        "delivery_start_time": data.get("delivery_start_time"),
        "payment_method": payment_method,
    }


def settings_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise invalid("body", "Envie um objeto JSON.")
    city = require_str(data, "city", label="a cidade", max_len=100)
    state = str(data.get("state") or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{2}", state):
        raise invalid("state", "Informe a UF com 2 letras.", "CONFIGURACAO_INVALIDA")
    ibge = re.sub(r"\D", "", str(data.get("ibge_code") or ""))
    if len(ibge) != 7:
        raise invalid("ibge_code", "O código IBGE deve ter 7 dígitos.", "CONFIGURACAO_INVALIDA")
    fee = parse_int(data.get("delivery_fee_cents"), "delivery_fee_cents", minimum=0)
    eta = parse_int(data.get("delivery_estimated_minutes"), "delivery_estimated_minutes", minimum=1)
    expiration = parse_int(data.get("order_expiration_minutes"), "order_expiration_minutes", minimum=1)
    min_advance = parse_int(data.get("min_advance_hours"), "min_advance_hours", minimum=0)
    max_days = parse_int(data.get("max_advance_days"), "max_advance_days", minimum=1)
    if max_days * 24 <= min_advance:
        raise invalid("max_advance_days", "A janela máxima deve ser maior que a antecedência mínima.", "CONFIGURACAO_INVALIDA")
    min_order = parse_int(data.get("min_order_cents", 0), "min_order_cents", minimum=0)
    whatsapp = re.sub(r"\D", "", str(data.get("whatsapp") or ""))
    if not re.fullmatch(r"[0-9]{10,15}", whatsapp):
        raise invalid("whatsapp", "Informe o WhatsApp com 10 a 15 dígitos.", "CONFIGURACAO_INVALIDA")
    pix_key = require_str(data, "pix_key", label="a chave PIX", max_len=140)
    pix_holder = require_str(data, "pix_holder_name", label="o titular da chave", max_len=140)
    return {
        "city": city,
        "state": state,
        "ibge_code": ibge,
        "delivery_fee_cents": fee,
        "delivery_estimated_minutes": eta,
        "order_expiration_minutes": expiration,
        "min_advance_hours": min_advance,
        "max_advance_days": max_days,
        "min_order_cents": min_order,
        "whatsapp": whatsapp,
        "pix_key": pix_key,
        "pix_holder_name": pix_holder,
    }


def business_hours_payload(data: dict) -> list[dict]:
    hours = data.get("hours") if isinstance(data, dict) else None
    if not isinstance(hours, list) or len(hours) != 7:
        raise invalid("hours", "Informe exatamente 7 dias de funcionamento.", "CONFIGURACAO_INVALIDA")
    result = []
    seen = set()
    for index, item in enumerate(hours):
        if not isinstance(item, dict):
            raise invalid(f"hours[{index}]", "Dia inválido.", "CONFIGURACAO_INVALIDA")
        weekday = parse_int(item.get("weekday"), f"hours[{index}].weekday", minimum=0, maximum=6)
        if weekday in seen:
            raise invalid("hours", "Cada dia da semana deve aparecer uma vez.", "CONFIGURACAO_INVALIDA")
        seen.add(weekday)
        is_open = parse_bool(item.get("is_open"))
        open_time = item.get("open_time")
        close_time = item.get("close_time")
        if is_open:
            open_t = parse_time(open_time, f"hours[{index}].open_time")
            close_t = parse_time(close_time, f"hours[{index}].close_time")
            if close_t <= open_t:
                raise invalid(f"hours[{index}].close_time", "O fechamento deve ser depois da abertura.", "CONFIGURACAO_INVALIDA")
            if open_t.minute not in (0, 30) or close_t.minute not in (0, 30):
                raise invalid("hours", "Os horários devem ser múltiplos de 30 minutos.", "CONFIGURACAO_INVALIDA")
            result.append({"weekday": weekday, "is_open": True, "open_time": open_t, "close_time": close_t})
        else:
            result.append({"weekday": weekday, "is_open": False, "open_time": None, "close_time": None})
    if seen != set(range(7)):
        raise invalid("hours", "Informe os sete dias da semana.", "CONFIGURACAO_INVALIDA")
    return sorted(result, key=lambda item: item["weekday"])


def product_payload(data: dict, *, partial: bool = False) -> dict:
    if not isinstance(data, dict):
        raise invalid("body", "Envie os dados do produto.")
    out: dict[str, Any] = {}
    if not partial or "name" in data:
        out["name"] = require_str(data, "name", label="o nome", max_len=120)
    if not partial or "description" in data:
        out["description"] = require_str(data, "description", label="a descrição")
    if not partial or "ingredients" in data:
        out["ingredients"] = require_str(data, "ingredients", label="os ingredientes")
    if not partial or "price_cents" in data:
        out["price_cents"] = parse_int(data.get("price_cents"), "price_cents", minimum=1)
    if not partial or "stock_quantity" in data:
        out["stock_quantity"] = parse_int(data.get("stock_quantity", 0), "stock_quantity", minimum=0)
    if "is_active" in data or not partial:
        out["is_active"] = parse_bool(data.get("is_active"), True)
    if "slug" in data and data.get("slug"):
        out["slug"] = require_str(data, "slug", label="o slug", max_len=140)
    if "image_url" in data:
        out["image_url"] = (str(data.get("image_url") or "").strip() or None)
    if not partial or "category_ids" in data:
        category_ids = data.get("category_ids")
        if not isinstance(category_ids, list) or not category_ids:
            raise invalid("category_ids", "Selecione ao menos uma categoria.")
        out["category_ids"] = [parse_uuid(value, "category_ids") for value in category_ids]
    return out


def coupon_payload(data: dict, *, partial: bool = False) -> dict:
    if not isinstance(data, dict):
        raise invalid("body", "Envie os dados do cupom.")
    out: dict[str, Any] = {}
    if not partial or "code" in data:
        code = str(data.get("code") or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]{3,40}", code):
            raise invalid("code", "O código deve ter 3 a 40 caracteres: A-Z, 0-9, _ ou -.")
        out["code"] = code
    if not partial or "type" in data:
        coupon_type = str(data.get("type") or "").strip().lower()
        if coupon_type not in {"percentual", "valor_fixo"}:
            raise invalid("type", "Escolha percentual ou valor fixo.")
        out["type"] = coupon_type
    if not partial or "value" in data:
        value = data.get("value")
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            raise invalid("value", "Informe o valor do desconto.")
        if numeric <= 0:
            raise invalid("value", "O valor deve ser maior que zero.")
        coupon_type = out.get("type") or str(data.get("type") or "")
        if coupon_type == "percentual" and numeric > 100:
            raise invalid("value", "O percentual deve ser no máximo 100.")
        out["value"] = round(numeric, 2)
    if "min_order_cents" in data or not partial:
        out["min_order_cents"] = parse_int(data.get("min_order_cents", 0), "min_order_cents", minimum=0)
    if "max_uses" in data or not partial:
        max_uses = data.get("max_uses")
        out["max_uses"] = None if max_uses in (None, "") else parse_int(max_uses, "max_uses", minimum=1)
    if "starts_at" in data or not partial:
        out["starts_at"] = parse_datetime(data.get("starts_at"), "starts_at")
    if "expires_at" in data or not partial:
        expires = data.get("expires_at")
        out["expires_at"] = None if expires in (None, "") else parse_datetime(expires, "expires_at")
    if out.get("expires_at") and out.get("starts_at") and out["expires_at"] <= out["starts_at"]:
        raise invalid("expires_at", "A validade final deve ser depois do início.")
    if "is_active" in data or not partial:
        out["is_active"] = parse_bool(data.get("is_active"), True)
    return out


def stock_payload(data: dict) -> dict:
    if not isinstance(data, dict):
        raise invalid("body", "Envie os dados do movimento.")
    movement_type = str(data.get("movement_type") or "").strip().lower()
    if movement_type not in {"reposicao", "ajuste"}:
        raise invalid("movement_type", "Escolha reposição ou ajuste.")
    quantity = parse_int(data.get("quantity"), "quantity", minimum=1)
    direction = str(data.get("direction") or "").strip().lower() or None
    if movement_type == "ajuste" and direction not in {"entrada", "saida"}:
        raise invalid("direction", "Para ajuste, informe entrada ou saída.")
    return {
        "movement_type": movement_type,
        "quantity": quantity,
        "direction": direction,
        "note": (str(data.get("note") or "").strip() or None),
    }


def category_payload(data: dict, *, partial: bool = False) -> dict:
    if not isinstance(data, dict):
        raise invalid("body", "Envie os dados da categoria.")
    out: dict[str, Any] = {}
    if not partial or "name" in data:
        out["name"] = require_str(data, "name", label="o nome", max_len=80)
    if not partial or "slug" in data:
        slug = str(data.get("slug") or "").strip().lower()
        if slug:
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
                raise invalid("slug", "Use apenas letras minúsculas, números e hífens.")
            out["slug"] = slug
    if "description" in data or not partial:
        out["description"] = (str(data.get("description") or "").strip() or None)
    return out
