"""Testes do upload de imagens via Supabase Storage (REST) e do fallback local."""

from __future__ import annotations

import io
import urllib.error

import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage

from app.errors import ApiError
from app.uploads import public_storage_url, save_product_image, storage_configured, upload_to_storage

SUPABASE_URL = "https://teste.supabase.co"
SERVICE_KEY = "chave-servico-de-teste"


def make_image_file(format_name: str = "PNG", filename: str = "cupcake.png") -> FileStorage:
    image = Image.new("RGB", (12, 12), (255, 105, 180))
    buffer = io.BytesIO()
    image.save(buffer, format=format_name)
    buffer.seek(0)
    return FileStorage(stream=buffer, filename=filename)


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def configure_storage(app, **overrides):
    app.config["SUPABASE_URL"] = overrides.get("SUPABASE_URL", SUPABASE_URL)
    app.config["SUPABASE_SERVICE_ROLE_KEY"] = overrides.get("SERVICE_KEY", SERVICE_KEY)
    app.config["SUPABASE_STORAGE_BUCKET"] = overrides.get("BUCKET", "produtos")
    app.config["SUPABASE_STORAGE_TIMEOUT"] = overrides.get("TIMEOUT", 15)


def test_storage_disabled_without_environment(app):
    with app.app_context():
        app.config["SUPABASE_URL"] = ""
        app.config["SUPABASE_SERVICE_ROLE_KEY"] = ""
        assert storage_configured() is False


def test_storage_enabled_when_configured(app):
    with app.app_context():
        configure_storage(app)
        assert storage_configured() is True


def test_public_url_format(app):
    with app.app_context():
        configure_storage(app)
        url = public_storage_url("abc123.webp")
    assert url == f"{SUPABASE_URL}/storage/v1/object/public/produtos/abc123.webp"


def test_upload_uses_rest_api_with_service_key(app, monkeypatch):
    captured = {}

    class CapturingResponse(FakeResponse):
        def __init__(self, request):
            self.request = request
            self.status = 200

    def fake_urlopen(request, timeout=None):
        captured["request"] = request
        captured["timeout"] = timeout
        return CapturingResponse(request)

    monkeypatch.setattr("app.uploads.urllib.request.urlopen", fake_urlopen)
    with app.app_context():
        configure_storage(app, TIMEOUT=7)
        url = upload_to_storage("imagem.webp", b"RIFF-conteudo-webp")

    request = captured["request"]
    assert request.full_url == f"{SUPABASE_URL}/storage/v1/object/produtos/imagem.webp"
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == f"Bearer {SERVICE_KEY}"
    assert request.get_header("Content-type") == "image/webp"
    assert request.get_header("X-upsert") == "false"
    assert request.data == b"RIFF-conteudo-webp"
    assert captured["timeout"] == 7
    assert url == f"{SUPABASE_URL}/storage/v1/object/public/produtos/imagem.webp"


def test_save_product_image_prefers_storage(app, tmp_path, monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["data"] = request.data
        return FakeResponse()

    monkeypatch.setattr("app.uploads.urllib.request.urlopen", fake_urlopen)
    app.config["UPLOAD_DIR"] = str(tmp_path)
    with app.app_context():
        configure_storage(app)
        url = save_product_image(make_image_file())
    assert url.startswith(f"{SUPABASE_URL}/storage/v1/object/public/produtos/")
    assert url.endswith(".webp")
    assert captured["data"][:4] == b"RIFF"  # bytes WebP válidos
    assert not list(tmp_path.iterdir()), "com Storage ativo nada deve ser gravado em disco"


def test_save_product_image_falls_back_to_disk(app, tmp_path):
    app.config["UPLOAD_DIR"] = str(tmp_path)
    app.config["SUPABASE_URL"] = ""
    app.config["SUPABASE_SERVICE_ROLE_KEY"] = ""
    with app.app_context():
        url = save_product_image(make_image_file())
    assert url.startswith("/assets/img/produtos/")
    assert url.endswith(".webp")
    filename = url.rsplit("/", 1)[-1]
    saved = tmp_path / filename
    assert saved.exists()
    assert saved.read_bytes()[:4] == b"RIFF"


def test_upload_http_error_raises_upload_falhou(app, monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 400, "The resource already exists", {}, None)

    monkeypatch.setattr("app.uploads.urllib.request.urlopen", fake_urlopen)
    with app.app_context():
        configure_storage(app)
        with pytest.raises(ApiError) as excinfo:
            upload_to_storage("imagem.webp", b"bytes")
    assert excinfo.value.code == "UPLOAD_IMAGEM_FALHOU"


def test_upload_network_error_raises_upload_falhou(app, monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.URLError("conexão recusada")

    monkeypatch.setattr("app.uploads.urllib.request.urlopen", fake_urlopen)
    with app.app_context():
        configure_storage(app)
        with pytest.raises(ApiError) as excinfo:
            upload_to_storage("imagem.webp", b"bytes")
    assert excinfo.value.code == "UPLOAD_IMAGEM_FALHOU"


def test_invalid_file_rejected_before_any_upload(app, monkeypatch):
    called = {"value": False}

    def fake_urlopen(request, timeout=None):
        called["value"] = True
        return FakeResponse()

    monkeypatch.setattr("app.uploads.urllib.request.urlopen", fake_urlopen)
    with app.app_context():
        configure_storage(app)
        invalid = FileStorage(stream=io.BytesIO(b"isto nao e uma imagem"), filename="texto.png")
        with pytest.raises(ApiError) as excinfo:
            save_product_image(invalid)
    assert excinfo.value.code == "ARQUIVO_INVALIDO"
    assert called["value"] is False
