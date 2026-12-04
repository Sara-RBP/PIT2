"""Integração com o ViaCEP e validação da área de entrega."""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

from flask import current_app

from ..errors import ApiError
from ..utils import money, normalize_cep
from .settings import get_settings


def lookup_cep(cep: str) -> dict:
    """Consulta o ViaCEP e devolve os campos normalizados.

    A função é separada para permitir substituição em testes sem acesso à rede.
    """
    base = current_app.config["VIACEP_BASE_URL"].rstrip("/")
    timeout = current_app.config["VIACEP_TIMEOUT"]
    url = f"{base}/{cep}/json/"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise ApiError("CEP_NAO_ENCONTRADO")
        raise ApiError("SERVICO_CEP_INDISPONIVEL")
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError):
        raise ApiError("SERVICO_CEP_INDISPONIVEL")
    try:
        data = json.loads(raw)
    except ValueError:
        raise ApiError("SERVICO_CEP_INDISPONIVEL")
    if not isinstance(data, dict) or data.get("erro") in (True, "true"):
        raise ApiError("CEP_NAO_ENCONTRADO")
    ibge = str(data.get("ibge") or "").strip()
    if len(ibge) != 7 or not ibge.isdigit():
        raise ApiError("SERVICO_CEP_INDISPONIVEL")
    return {
        "cep": cep,
        "ibge_code": ibge,
        "city": str(data.get("localidade") or "").strip(),
        "state": str(data.get("uf") or "").strip().upper(),
        "street": str(data.get("logradouro") or "").strip(),
        "neighborhood": str(data.get("bairro") or "").strip(),
    }


def validate_delivery_cep(raw_cep) -> dict:
    cep = normalize_cep(raw_cep)
    address = lookup_cep(cep)
    settings = get_settings()
    if address["ibge_code"] != settings["ibge_code"]:
        raise ApiError(
            "ENDERECO_NAO_ATENDIDO",
            details=[{"field": "cep", "message": "O CEP informado pertence a outro município."}],
        )
    return {
        "cep": cep,
        "ibge_code": address["ibge_code"],
        "city": address["city"] or settings["city"],
        "state": address["state"] or settings["state"],
        "street": address["street"],
        "neighborhood": address["neighborhood"],
        "attended": True,
        "delivery_fee_cents": settings["delivery_fee_cents"],
        "delivery_fee_formatted": money(settings["delivery_fee_cents"]),
        "delivery_estimated_minutes": settings["delivery_estimated_minutes"],
    }
