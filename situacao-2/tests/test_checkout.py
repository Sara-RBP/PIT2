"""Testes do preview e da criação de pedidos."""

from __future__ import annotations

from datetime import timedelta

from app.db import execute, fetch_one
from app.utils import now_sp

from .conftest import checkout_body, get_next_slot


def test_preview_calculates_totals(client, app, viacep_ok):
    response = client.post("/api/v1/checkout/preview", json=checkout_body(app))
    assert response.status_code == 200, response.get_json()
    data = response.get_json()["data"]
    assert data["subtotal_cents"] == 3200
    assert data["discount_cents"] == 320
    assert data["delivery_fee_cents"] == 800
    assert data["total_cents"] == 3680
    assert data["total_formatted"] == "R$ 36,80"
    assert data["coupon"]["code"] == "BEMVINDO10"
    assert data["slot"]["start_time"]
    assert data["delivery"]["ibge_code"] == "4101804"


def test_preview_rejects_sold_out_product(client, app, viacep_ok):
    body = checkout_body(
        app,
        items=[{"product_id": "11111111-1111-4111-8111-111111111105", "quantity": 1}],
    )
    response = client.post("/api/v1/checkout/preview", json=body)
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "PRODUTO_INDISPONIVEL"


def test_preview_rejects_quantity_above_stock(client, app, viacep_ok):
    body = checkout_body(
        app,
        items=[{"product_id": "11111111-1111-4111-8111-111111111101", "quantity": 50}],
    )
    response = client.post("/api/v1/checkout/preview", json=body)
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "ESTOQUE_INSUFICIENTE"


def test_preview_rejects_invalid_coupon(client, app, viacep_ok):
    body = checkout_body(app, coupon="NAOEXISTE")
    response = client.post("/api/v1/checkout/preview", json=body)
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "CUPOM_INVALIDO"


def test_preview_rejects_blocked_slot(client, app, viacep_ok):
    delivery_date, start_time = get_next_slot(app)
    with app.app_context():
        execute(
            "update public.delivery_slots set is_blocked = true, blocked_reason = 'Feriado' "
            "where slot_date = %s and start_time = %s",
            [delivery_date, start_time],
        )
    body = checkout_body(app, slot=(delivery_date, start_time))
    response = client.post("/api/v1/checkout/preview", json=body)
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "SLOT_INDISPONIVEL"


def test_preview_rejects_empty_items(client, app, viacep_ok):
    body = checkout_body(app)
    body["items"] = []
    response = client.post("/api/v1/checkout/preview", json=body)
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "DADOS_INVALIDOS"


def test_create_order_reserves_stock_slot_and_coupon(client, app, viacep_ok):
    body = checkout_body(app)
    response = client.post("/api/v1/orders", json=body)
    assert response.status_code == 201, response.get_json()
    order = response.get_json()["data"]
    assert order["order_number"] == 1001
    assert order["status"] == "aguardando_pagamento"
    assert order["payment_status"] == "pendente"
    assert order["total_cents"] == 3680
    assert order["pix"]["key"] == "chave-pix-exemplo@exemplo.com"
    assert len(order["items"]) == 2

    with app.app_context():
        product = fetch_one(
            "select stock_quantity, reserved_quantity, available_quantity from public.products where id = %s",
            ["11111111-1111-4111-8111-111111111101"],
        )
        assert product == {
            "stock_quantity": 15,
            "reserved_quantity": 2,
            "available_quantity": 13,
        }
        slot = fetch_one(
            "select order_id from public.delivery_slots where slot_date = %s and start_time = %s",
            [body["delivery_date"], body["delivery_start_time"]],
        )
        assert str(slot["order_id"]) == order["id"]
        coupon = fetch_one("select used_count from public.coupons where code = 'BEMVINDO10'")
        assert coupon["used_count"] == 1
        history = fetch_one(
            "select count(*)::int as total from public.order_status_history where order_id = %s",
            [order["id"]],
        )
        assert history["total"] == 1


def test_second_order_same_slot_is_rejected(client, app, viacep_ok):
    first = checkout_body(app)
    assert client.post("/api/v1/orders", json=first).status_code == 201
    second = checkout_body(app, coupon=None, slot=(first["delivery_date"], first["delivery_start_time"]))
    response = client.post("/api/v1/orders", json=second)
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "SLOT_INDISPONIVEL"

    with app.app_context():
        count = fetch_one("select count(*)::int as total from public.orders")
        assert count["total"] == 1


def test_order_lookup_requires_number_and_email(client, app, viacep_ok):
    created = client.post("/api/v1/orders", json=checkout_body(app)).get_json()["data"]
    response = client.post(
        "/api/v1/orders/lookup",
        json={"order_number": created["order_number"], "email": "maria@example.com"},
    )
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["order_number"] == created["order_number"]
    assert data["history"][0]["to_status"] == "aguardando_pagamento"
    assert "address" not in data
    assert "pix" not in data

    wrong = client.post(
        "/api/v1/orders/lookup",
        json={"order_number": created["order_number"], "email": "outra@example.com"},
    )
    assert wrong.status_code == 404
    assert wrong.get_json()["error"]["code"] == "PEDIDO_NAO_ENCONTRADO"


def test_idempotency_key_returns_same_order(client, app, viacep_ok):
    body = checkout_body(app)
    headers = {"Idempotency-Key": "teste-idempotencia-1"}
    first = client.post("/api/v1/orders", json=body, headers=headers)
    second = client.post("/api/v1/orders", json=body, headers=headers)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.get_json()["data"]["order_number"] == second.get_json()["data"]["order_number"]
    with app.app_context():
        count = fetch_one("select count(*)::int as total from public.orders")
        assert count["total"] == 1


def test_expired_order_releases_resources_on_lookup(client, app, viacep_ok):
    created = client.post("/api/v1/orders", json=checkout_body(app)).get_json()["data"]
    with app.app_context():
        execute(
            "update public.orders set created_at = now() - interval '1 hour', expires_at = now() - interval '1 minute' where id = %s",
            [created["id"]],
        )
    response = client.post(
        "/api/v1/orders/lookup",
        json={"order_number": created["order_number"], "email": "maria@example.com"},
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == "cancelado"

    with app.app_context():
        product = fetch_one(
            "select reserved_quantity from public.products where id = %s",
            ["11111111-1111-4111-8111-111111111101"],
        )
        assert product["reserved_quantity"] == 0
        slot = fetch_one(
            "select order_id from public.delivery_slots where slot_date = %s and start_time = %s",
            [created["delivery"]["date"], created["delivery"]["start_time"]],
        )
        assert slot["order_id"] is None
        coupon = fetch_one("select used_count from public.coupons where code = 'BEMVINDO10'")
        assert coupon["used_count"] == 0
        order = fetch_one("select cancel_reason, payment_status from public.orders where id = %s", [created["id"]])
        assert order["cancel_reason"] == "expirado"
        assert order["payment_status"] == "cancelado"


def test_coupon_exhaustion_does_not_reserve_stock(client, app, viacep_ok):
    with app.app_context():
        execute("update public.coupons set max_uses = 1, used_count = 1 where code = 'BEMVINDO10'")
    response = client.post("/api/v1/orders", json=checkout_body(app))
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "CUPOM_ESGOTADO"
    with app.app_context():
        product = fetch_one(
            "select reserved_quantity from public.products where id = %s",
            ["11111111-1111-4111-8111-111111111101"],
        )
        assert product["reserved_quantity"] == 0
        count = fetch_one("select count(*)::int as total from public.orders")
        assert count["total"] == 0
