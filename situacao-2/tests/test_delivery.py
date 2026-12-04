"""Testes de CEP, área de entrega e slots."""

from __future__ import annotations

import urllib.error

from app.errors import ApiError
from app.services import cep as cep_service


def test_cep_attended(client, viacep_ok):
    response = client.get("/api/v1/delivery/cep/83702-000")
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["cep"] == "83702000"
    assert data["ibge_code"] == "4101804"
    assert data["city"] == "Araucária"
    assert data["attended"] is True
    assert data["delivery_fee_cents"] == 800


def test_cep_invalid(client):
    response = client.get("/api/v1/delivery/cep/123")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "CEP_INVALIDO"


def test_cep_outside_delivery_area(client, monkeypatch):
    def fake_lookup(_cep):
        return {
            "cep": "80000000",
            "ibge_code": "4106902",
            "city": "Curitiba",
            "state": "PR",
            "street": "Rua XV",
            "neighborhood": "Centro",
        }

    monkeypatch.setattr(cep_service, "lookup_cep", fake_lookup)
    response = client.get("/api/v1/delivery/cep/80000-000")
    assert response.status_code == 422
    body = response.get_json()
    assert body["error"]["code"] == "ENDERECO_NAO_ATENDIDO"
    assert body["error"]["details"][0]["field"] == "cep"


def test_cep_not_found(client, monkeypatch):
    def fake_lookup(_cep):
        raise ApiError("CEP_NAO_ENCONTRADO")

    monkeypatch.setattr(cep_service, "lookup_cep", fake_lookup)
    response = client.get("/api/v1/delivery/cep/99999-999")
    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "CEP_NAO_ENCONTRADO"


def test_cep_service_unavailable(client, monkeypatch):
    def fake_lookup(_cep):
        raise ApiError("SERVICO_CEP_INDISPONIVEL")

    monkeypatch.setattr(cep_service, "lookup_cep", fake_lookup)
    response = client.get("/api/v1/delivery/cep/83702-000")
    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "SERVICO_CEP_INDISPONIVEL"


class _FakeResponse:
    def __init__(self, body: bytes):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def test_lookup_cep_parses_viacep(monkeypatch, app):
    monkeypatch.setattr(
        cep_service.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: _FakeResponse(
            b'{"cep":"83702-000","ibge":"4101804","localidade":"Arauc\\u00e1ria","uf":"PR","logradouro":"Rua das Flores","bairro":"Centro"}'
        ),
    )
    with app.app_context():
        data = cep_service.lookup_cep("83702000")
    assert data["ibge_code"] == "4101804"
    assert data["city"] == "Araucária"


def test_lookup_cep_handles_viacep_error_flag(monkeypatch, app):
    monkeypatch.setattr(
        cep_service.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: _FakeResponse(b'{"erro": true}'),
    )
    with app.app_context():
        try:
            cep_service.lookup_cep("99999999")
        except ApiError as exc:
            assert exc.code == "CEP_NAO_ENCONTRADO"
        else:
            raise AssertionError("Deveria ter levantado CEP_NAO_ENCONTRADO")


def test_lookup_cep_handles_http_error(monkeypatch, app):
    def fail(*_args, **_kwargs):
        raise urllib.error.HTTPError("http://viacep.invalid", 500, "erro", {}, None)

    monkeypatch.setattr(cep_service.urllib.request, "urlopen", fail)
    with app.app_context():
        try:
            cep_service.lookup_cep("83702000")
        except ApiError as exc:
            assert exc.code == "SERVICO_CEP_INDISPONIVEL"
        else:
            raise AssertionError("Deveria ter levantado SERVICO_CEP_INDISPONIVEL")


def test_slots_are_30_minutes_and_respect_rules(client):
    response = client.get("/api/v1/delivery/slots?days=7")
    assert response.status_code == 200
    payload = response.get_json()
    days = payload["data"]
    assert days
    assert payload["meta"]["slot_interval_minutes"] == 30
    assert payload["meta"]["min_advance_hours"] == 2
    for day in days:
        assert len(day["slots"]) == 18
        for slot in day["slots"]:
            hour, minute = slot["start_time"].split(":")
            assert int(minute) in (0, 30)
            assert slot["end_time"] > slot["start_time"]
            assert "order_id" not in slot
        assert day["slots"][-1]["end_time"] == "18:00"


def test_slots_include_unavailable_reasons(client, app):
    from app.db import execute, fetch_one

    with app.app_context():
        slot = fetch_one(
            "select id, slot_date, start_time from public.delivery_slots order by slot_date, start_time limit 1"
        )
        execute("update public.delivery_slots set is_blocked = true, blocked_reason = 'Feriado' where id = %s", [slot["id"]])
    response = client.get("/api/v1/delivery/slots?days=7")
    assert response.status_code == 200
    days = response.get_json()["data"]
    assert days
    found = None
    for day in days:
        if day["date"] == slot["slot_date"].isoformat():
            found = next(item for item in day["slots"] if item["start_time"] == slot["start_time"].strftime("%H:%M"))
            break
    assert found is not None, "o slot bloqueado deveria aparecer na janela de 7 dias"
    assert found["available"] is False
    assert found["reason"] == "bloqueado"
