"""Fixtures compartilhadas dos testes da Situação 2."""

from __future__ import annotations

import os
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pgserver
import pytest

from app import create_app

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "documentação" / "situacao-1" / "banco" / "schema.sql"
SEED = ROOT / "documentação" / "situacao-1" / "banco" / "seed.sql"
TRUNCATE = """
truncate table
  public.inventory_movements,
  public.order_status_history,
  public.order_items,
  public.orders,
  public.delivery_slots,
  public.product_categories,
  public.coupons,
  public.products,
  public.categories,
  public.business_hours,
  public.store_settings,
  public.admin_users
restart identity cascade;
"""


@pytest.fixture(scope="session")
def pg_server():
    base = Path(tempfile.mkdtemp(prefix="sara-pg-", dir="/tmp/opencode"))
    server = pgserver.get_server(base / "data", cleanup_mode="delete")
    server.psql("\\set ON_ERROR_STOP on\n" + SCHEMA.read_text(encoding="utf-8"))
    server.psql("\\set ON_ERROR_STOP on\n" + SEED.read_text(encoding="utf-8"))
    yield server
    server.cleanup()


@pytest.fixture(scope="session")
def database_url(pg_server):
    return pg_server.get_uri()


@pytest.fixture()
def app(database_url, pg_server):
    pg_server.psql(
        "\\set ON_ERROR_STOP on\n"
        + TRUNCATE
        + SEED.read_text(encoding="utf-8")
    )
    application = create_app(
        overrides={
            "TESTING": True,
            "DATABASE_URL": database_url,
            "SECRET_KEY": "test-secret",
            "RATELIMIT_ENABLED": False,
            "VIACEP_BASE_URL": "http://viacep.invalid/ws",
            "SESSION_COOKIE_SECURE": False,
        }
    )
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db(app):
    from app.db import get_db

    with app.app_context():
        yield get_db()


@pytest.fixture()
def viacep_ok(monkeypatch):
    from app.services import cep

    def fake_lookup(cep_value: str):
        return {
            "cep": cep_value,
            "ibge_code": "4101804",
            "city": "Araucária",
            "state": "PR",
            "street": "Rua das Flores",
            "neighborhood": "Centro",
        }

    monkeypatch.setattr(cep, "lookup_cep", fake_lookup)


@pytest.fixture()
def admin_session(client):
    response = client.post(
        "/api/v1/admin/login",
        json={"email": "admin@saracupcakes.com.br", "password": "SaraAdmin@2026"},
    )
    assert response.status_code == 200, response.get_json()
    token = response.get_json()["data"]["csrf_token"]
    return {"client": client, "csrf": token, "headers": {"X-CSRF-Token": token}}


def get_next_slot(app, *, minimum_hours: int = 3) -> tuple[str, str]:
    from app.db import fetch_one

    with app.app_context():
        row = fetch_one(
            """
            select slot_date, start_time
              from public.vw_delivery_slots_public
             where is_available
               and (slot_date + start_time) >= (now() at time zone 'America/Sao_Paulo') + make_interval(hours => %s)
             order by slot_date, start_time
             limit 1
            """,
            [minimum_hours],
        )
    assert row, "O seed deveria ter ao menos um slot disponível."
    return row["slot_date"].isoformat(), row["start_time"].strftime("%H:%M")


def checkout_body(app, *, coupon: str | None = "BEMVINDO10", items=None, slot=None):
    delivery_date, start_time = slot or get_next_slot(app)
    return {
        "cep": "83702-000",
        "customer": {
            "name": "Maria da Silva",
            "email": "maria@example.com",
            "phone": "41999999999",
        },
        "address": {
            "street": "Rua das Flores",
            "number": "123",
            "complement": "Apto 4",
            "neighborhood": "Centro",
        },
        "items": items
        or [
            {"product_id": "11111111-1111-4111-8111-111111111101", "quantity": 2},
            {"product_id": "11111111-1111-4111-8111-111111111103", "quantity": 1},
        ],
        "coupon_code": coupon,
        "delivery_date": delivery_date,
        "delivery_start_time": start_time,
        "payment_method": "pix",
    }


@pytest.fixture()
def order_factory(app, client, viacep_ok):
    def create(**kwargs):
        response = client.post("/api/v1/orders", json=checkout_body(app, **kwargs))
        assert response.status_code == 201, response.get_json()
        return response.get_json()["data"]

    return create
