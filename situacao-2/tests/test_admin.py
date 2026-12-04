"""Testes do painel administrativo e das regras de pedido."""

from __future__ import annotations

import io

from PIL import Image

from app.db import execute, fetch_one

from .conftest import checkout_body, get_next_slot


def test_admin_login_session_and_logout(client):
    response = client.post(
        "/api/v1/admin/login",
        json={"email": "admin@saracupcakes.com.br", "password": "SaraAdmin@2026"},
    )
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["user"]["email"] == "admin@saracupcakes.com.br"
    assert data["csrf_token"]

    session = client.get("/api/v1/admin/session").get_json()["data"]
    assert session["authenticated"] is True
    assert session["csrf_token"] == data["csrf_token"]

    logout = client.post("/api/v1/admin/logout", headers={"X-CSRF-Token": data["csrf_token"]})
    assert logout.status_code == 204
    assert client.get("/api/v1/admin/dashboard").status_code == 401


def test_admin_login_rejects_wrong_password_and_inactive_user(client, app):
    wrong = client.post(
        "/api/v1/admin/login",
        json={"email": "admin@saracupcakes.com.br", "password": "errada"},
    )
    assert wrong.status_code == 401
    assert wrong.get_json()["error"]["code"] == "CREDENCIAIS_INVALIDAS"

    with app.app_context():
        execute("update public.admin_users set is_active = false where email = 'admin@saracupcakes.com.br'")
    inactive = client.post(
        "/api/v1/admin/login",
        json={"email": "admin@saracupcakes.com.br", "password": "SaraAdmin@2026"},
    )
    assert inactive.status_code == 403
    assert inactive.get_json()["error"]["code"] == "ACESSO_NEGADO"


def test_admin_requires_login_and_csrf(client, admin_session):
    anonymous = client.application.test_client()
    assert anonymous.get("/api/v1/admin/dashboard").status_code == 401

    no_csrf = client.post("/api/v1/admin/categories", json={"name": "Sem CSRF"})
    assert no_csrf.status_code == 403
    assert no_csrf.get_json()["error"]["code"] == "ACESSO_NEGADO"


def test_dashboard_counts_orders(admin_session, order_factory):
    client = admin_session["client"]
    order_factory()
    response = client.get("/api/v1/admin/dashboard")
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["orders_today"] == 1
    assert data["orders_pending_payment"] == 1
    assert data["orders_in_progress"] == 0
    assert data["revenue_today_cents"] == 0
    assert data["config_warning"] is not None


def test_admin_settings_update_reflects_public(client, admin_session):
    client = admin_session["client"]
    current = client.get("/api/v1/admin/settings").get_json()["data"]
    current["delivery_fee_cents"] = 950
    current["delivery_estimated_minutes"] = 75
    response = client.put("/api/v1/admin/settings", json=current, headers=admin_session["headers"])
    assert response.status_code == 200
    assert response.get_json()["data"]["delivery_fee_cents"] == 950

    public = client.get("/api/v1/store/public").get_json()["data"]
    assert public["delivery_fee_cents"] == 950
    assert public["delivery_estimated_minutes"] == 75

    invalid = dict(current, state="Paraná")
    response = client.put("/api/v1/admin/settings", json=invalid, headers=admin_session["headers"])
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "CONFIGURACAO_INVALIDA"


def test_admin_business_hours_regenerate_slots(client, admin_session, app):
    client = admin_session["client"]
    hours = client.get("/api/v1/admin/business-hours").get_json()["data"]
    monday = next(item for item in hours if item["weekday"] == 1)
    monday["open_time"] = "10:00"
    monday["close_time"] = "12:00"
    response = client.put(
        "/api/v1/admin/business-hours",
        json={"hours": hours},
        headers=admin_session["headers"],
    )
    assert response.status_code == 200
    updated = next(item for item in response.get_json()["data"] if item["weekday"] == 1)
    assert updated["open_time"] == "10:00"

    slots = client.get("/api/v1/delivery/slots?days=14").get_json()["data"]
    for day in slots:
        if day["weekday"] == 1:
            assert [slot["start_time"] for slot in day["slots"]] == ["10:00", "10:30", "11:00", "11:30"]
            break
    else:
        raise AssertionError("Deveria haver uma segunda-feira na janela.")


def test_admin_product_crud_and_stock(client, admin_session, app, tmp_path):
    client = admin_session["client"]
    app.config["UPLOAD_DIR"] = str(tmp_path)
    categories = client.get("/api/v1/admin/categories").get_json()["data"]
    category_id = categories[0]["id"]

    created = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Cupcake de Teste",
            "description": "Massa de baunilha.",
            "ingredients": "Farinha, ovos, leite e açúcar.",
            "price_cents": 900,
            "stock_quantity": 5,
            "category_ids": [category_id],
        },
        headers=admin_session["headers"],
    )
    assert created.status_code == 201, created.get_json()
    product = created.get_json()["data"]
    assert product["slug"] == "cupcake-de-teste"
    assert product["stock_quantity"] == 5
    assert product["reserved_quantity"] == 0

    updated = client.put(
        f"/api/v1/admin/products/{product['id']}",
        json={"price_cents": 950, "stock_quantity": 8},
        headers=admin_session["headers"],
    )
    assert updated.status_code == 200
    assert updated.get_json()["data"]["price_cents"] == 950
    assert updated.get_json()["data"]["stock_quantity"] == 8

    with app.app_context():
        movement = fetch_one(
            "select movement_type, quantity, stock_after from public.inventory_movements "
            "where product_id = %s order by created_at desc limit 1",
            [product["id"]],
        )
        assert movement == {"movement_type": "ajuste", "quantity": 3, "stock_after": 8}

    restock = client.patch(
        f"/api/v1/admin/products/{product['id']}/stock",
        json={"movement_type": "reposicao", "quantity": 4, "note": "Reposição"},
        headers=admin_session["headers"],
    )
    assert restock.status_code == 200
    assert restock.get_json()["data"]["available_quantity"] == 12

    too_much = client.patch(
        f"/api/v1/admin/products/{product['id']}/stock",
        json={"movement_type": "ajuste", "direction": "saida", "quantity": 100},
        headers=admin_session["headers"],
    )
    assert too_much.status_code == 409
    assert too_much.get_json()["error"]["code"] == "ESTOQUE_INSUFICIENTE"

    deleted = client.delete(
        f"/api/v1/admin/products/{product['id']}",
        headers=admin_session["headers"],
    )
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/products/{product['slug']}").status_code == 404
    admin_list = client.get("/api/v1/admin/products?per_page=100").get_json()["data"]
    inactive = next(item for item in admin_list if item["id"] == product["id"])
    assert inactive["is_active"] is False


def test_admin_product_image_upload(client, admin_session, app, tmp_path):
    client = admin_session["client"]
    app.config["UPLOAD_DIR"] = str(tmp_path)
    category_id = client.get("/api/v1/admin/categories").get_json()["data"][0]["id"]
    image = Image.new("RGB", (10, 10), (255, 105, 180))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    response = client.post(
        "/api/v1/admin/products",
        data={
            "name": "Cupcake com Imagem",
            "description": "Teste de upload.",
            "ingredients": "Farinha e açúcar.",
            "price_cents": "1000",
            "stock_quantity": "2",
            "category_ids": category_id,
            "image": (buffer, "cupcake.png"),
        },
        content_type="multipart/form-data",
        headers=admin_session["headers"],
    )
    assert response.status_code == 201, response.get_json()
    image_url = response.get_json()["data"]["image_url"]
    assert image_url.startswith("/assets/img/produtos/")
    assert image_url.endswith(".webp")
    assert (tmp_path / image_url.rsplit("/", 1)[-1]).exists()


def test_admin_category_crud(client, admin_session, app):
    client = admin_session["client"]
    created = client.post(
        "/api/v1/admin/categories",
        json={"name": "Sazonal", "description": "Edições limitadas."},
        headers=admin_session["headers"],
    )
    assert created.status_code == 201
    category = created.get_json()["data"]
    assert category["slug"] == "sazonal"

    updated = client.put(
        f"/api/v1/admin/categories/{category['id']}",
        json={"name": "Sazonal de Inverno"},
        headers=admin_session["headers"],
    )
    assert updated.status_code == 200
    assert updated.get_json()["data"]["name"] == "Sazonal de Inverno"

    deleted = client.delete(f"/api/v1/admin/categories/{category['id']}", headers=admin_session["headers"])
    assert deleted.status_code == 204

    linked = client.delete(
        "/api/v1/admin/categories/22222222-2222-4222-8222-222222222201",
        headers=admin_session["headers"],
    )
    assert linked.status_code == 400
    assert linked.get_json()["error"]["code"] == "DADOS_INVALIDOS"


def test_admin_coupon_crud(client, admin_session):
    client = admin_session["client"]
    created = client.post(
        "/api/v1/admin/coupons",
        json={
            "code": "OUTONO15",
            "type": "valor_fixo",
            "value": 1.5,
            "min_order_cents": 1000,
            "max_uses": 10,
            "starts_at": "2026-11-01T00:00:00-03:00",
            "expires_at": "2027-01-31T23:59:59-03:00",
            "is_active": True,
        },
        headers=admin_session["headers"],
    )
    assert created.status_code == 201, created.get_json()
    coupon = created.get_json()["data"]
    assert coupon["code"] == "OUTONO15"
    assert coupon["type_label"] == "Valor fixo"

    duplicate = client.post(
        "/api/v1/admin/coupons",
        json={
            "code": "OUTONO15",
            "type": "percentual",
            "value": 10,
            "starts_at": "2026-11-01T00:00:00-03:00",
        },
        headers=admin_session["headers"],
    )
    assert duplicate.status_code == 400

    updated = client.put(
        f"/api/v1/admin/coupons/{coupon['id']}",
        json={"is_active": False},
        headers=admin_session["headers"],
    )
    assert updated.status_code == 200
    assert updated.get_json()["data"]["is_active"] is False

    deleted = client.delete(f"/api/v1/admin/coupons/{coupon['id']}", headers=admin_session["headers"])
    assert deleted.status_code == 204


def test_admin_order_list_detail_and_payment_flow(client, admin_session, order_factory):
    client = admin_session["client"]
    created = order_factory()
    listing = client.get("/api/v1/admin/orders?q=Maria").get_json()
    assert listing["meta"]["total"] == 1
    assert listing["data"][0]["order_number"] == created["order_number"]

    detail = client.get(f"/api/v1/admin/orders/{created['id']}").get_json()["data"]
    assert detail["customer"]["email"] == "maria@example.com"
    assert detail["address"]["city"] == "Araucária"
    assert detail["coupon_code"] == "BEMVINDO10"
    assert len(detail["items"]) == 2

    paid = client.patch(
        f"/api/v1/admin/orders/{created['id']}/confirm-payment",
        json={"note": "Comprovante recebido."},
        headers=admin_session["headers"],
    )
    assert paid.status_code == 200
    assert paid.get_json()["data"]["status"] == "pago"
    assert paid.get_json()["data"]["payment_status"] == "aprovado"

    with app_context(client):
        product = fetch_one(
            "select stock_quantity, reserved_quantity from public.products where id = %s",
            ["11111111-1111-4111-8111-111111111101"],
        )
        assert product == {"stock_quantity": 13, "reserved_quantity": 0}

    repeat = client.patch(
        f"/api/v1/admin/orders/{created['id']}/confirm-payment",
        json={},
        headers=admin_session["headers"],
    )
    assert repeat.status_code == 409
    assert repeat.get_json()["error"]["code"] == "TRANSICAO_INVALIDA"


def app_context(client):
    return client.application.app_context()


def test_admin_order_status_machine(client, admin_session, order_factory):
    client = admin_session["client"]
    created = order_factory()
    client.patch(
        f"/api/v1/admin/orders/{created['id']}/confirm-payment",
        json={},
        headers=admin_session["headers"],
    )
    invalid = client.patch(
        f"/api/v1/admin/orders/{created['id']}/status",
        json={"status": "entregue"},
        headers=admin_session["headers"],
    )
    assert invalid.status_code == 409
    assert invalid.get_json()["error"]["code"] == "TRANSICAO_INVALIDA"

    for target in ("em_preparo", "pronto_para_entrega", "saiu_para_entrega", "entregue"):
        response = client.patch(
            f"/api/v1/admin/orders/{created['id']}/status",
            json={"status": target, "note": f"Status {target}"},
            headers=admin_session["headers"],
        )
        assert response.status_code == 200, response.get_json()
        assert response.get_json()["data"]["status"] == target

    delivered = client.get(f"/api/v1/admin/orders/{created['id']}").get_json()["data"]
    assert delivered["delivered_at"]
    assert len(delivered["history"]) == 6

    cancel = client.patch(
        f"/api/v1/admin/orders/{created['id']}/cancel",
        json={"reason": "cancelado_pelo_admin"},
        headers=admin_session["headers"],
    )
    assert cancel.status_code == 409


def test_admin_cancel_pending_order_releases_resources(client, admin_session, order_factory, app):
    client = admin_session["client"]
    created = order_factory()
    response = client.patch(
        f"/api/v1/admin/orders/{created['id']}/cancel",
        json={"reason": "cancelado_pelo_admin", "note": "Cliente desistiu."},
        headers=admin_session["headers"],
    )
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["status"] == "cancelado"
    assert data["payment_status"] == "cancelado"
    assert data["cancel_reason"] == "cancelado_pelo_admin"

    with app.app_context():
        product = fetch_one(
            "select stock_quantity, reserved_quantity from public.products where id = %s",
            ["11111111-1111-4111-8111-111111111101"],
        )
        assert product == {"stock_quantity": 15, "reserved_quantity": 0}
        slot = fetch_one(
            "select order_id from public.delivery_slots where slot_date = %s and start_time = %s",
            [created["delivery"]["date"], created["delivery"]["start_time"]],
        )
        assert slot["order_id"] is None
        coupon = fetch_one("select used_count from public.coupons where code = 'BEMVINDO10'")
        assert coupon["used_count"] == 0


def test_admin_cancel_paid_order_refunds_stock(client, admin_session, order_factory, app):
    client = admin_session["client"]
    created = order_factory()
    client.patch(
        f"/api/v1/admin/orders/{created['id']}/confirm-payment",
        json={},
        headers=admin_session["headers"],
    )
    response = client.patch(
        f"/api/v1/admin/orders/{created['id']}/cancel",
        json={"reason": "cancelado_pelo_admin", "note": "Reembolso."},
        headers=admin_session["headers"],
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["payment_status"] == "reembolsado"
    with app.app_context():
        product = fetch_one(
            "select stock_quantity, reserved_quantity from public.products where id = %s",
            ["11111111-1111-4111-8111-111111111101"],
        )
        assert product == {"stock_quantity": 15, "reserved_quantity": 0}


def test_admin_confirm_expired_order_cancels_and_releases(client, admin_session, order_factory, app):
    client = admin_session["client"]
    created = order_factory()
    with app.app_context():
        execute(
            "update public.orders set created_at = now() - interval '1 hour', expires_at = now() - interval '1 minute' where id = %s",
            [created["id"]],
        )
    response = client.patch(
        f"/api/v1/admin/orders/{created['id']}/confirm-payment",
        json={},
        headers=admin_session["headers"],
    )
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "PEDIDO_EXPIRADO"
    with app.app_context():
        order = fetch_one("select status, cancel_reason from public.orders where id = %s", [created["id"]])
        assert order == {"status": "cancelado", "cancel_reason": "expirado"}
        product = fetch_one(
            "select reserved_quantity from public.products where id = %s",
            ["11111111-1111-4111-8111-111111111101"],
        )
        assert product["reserved_quantity"] == 0


def test_admin_slots_block_and_unblock(client, admin_session, order_factory):
    client = admin_session["client"]
    slots = client.get("/api/v1/admin/delivery-slots?only_available=true").get_json()["data"]
    slot = slots[0]
    blocked = client.patch(
        "/api/v1/admin/delivery-slots",
        json={"slot_ids": [slot["id"]], "is_blocked": True, "blocked_reason": "Feriado municipal"},
        headers=admin_session["headers"],
    )
    assert blocked.status_code == 200
    assert any(item["is_blocked"] for item in blocked.get_json()["data"] if item["id"] == slot["id"])

    unblocked = client.patch(
        "/api/v1/admin/delivery-slots",
        json={"slot_ids": [slot["id"]], "is_blocked": False},
        headers=admin_session["headers"],
    )
    assert unblocked.status_code == 200
    assert all(not item["is_blocked"] for item in unblocked.get_json()["data"] if item["id"] == slot["id"])

    created = order_factory()
    reserved = client.get("/api/v1/admin/delivery-slots?only_available=false").get_json()["data"]
    reserved_slot = next(item for item in reserved if item["order_number"] == created["order_number"])
    response = client.patch(
        "/api/v1/admin/delivery-slots",
        json={"slot_ids": [reserved_slot["id"]], "is_blocked": True, "blocked_reason": "Teste"},
        headers=admin_session["headers"],
    )
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "SLOT_INDISPONIVEL"
