"""Upload e tratamento de imagens de produto.

Estratégia de armazenamento:

- **Supabase Storage (produção):** quando `SUPABASE_URL` e
  `SUPABASE_SERVICE_ROLE_KEY` estão configuradas, a imagem convertida é
  enviada para o bucket público via API REST do Supabase
  (`POST /storage/v1/object/{bucket}/{arquivo}`) e a URL pública absoluta é
  retornada. O upload é feito com `urllib` (stdlib), no mesmo padrão da
  integração ViaCEP — sem SDK adicional.

- **Disco local (desenvolvimento):** sem essas variáveis, o arquivo WebP é
  gravado em `UPLOAD_DIR` e o caminho relativo é retornado, como sempre foi.
"""

from __future__ import annotations

import io
import socket
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from .errors import ApiError

ALLOWED_FORMATS = {"WEBP", "PNG", "JPEG"}
MAX_DIMENSION = 1200
WEBP_QUALITY = 86


def storage_configured() -> bool:
    """Indica se o Supabase Storage está habilitado pelas variáveis de ambiente."""
    return bool(
        current_app.config.get("SUPABASE_URL")
        and current_app.config.get("SUPABASE_SERVICE_ROLE_KEY")
    )


def public_storage_url(filename: str) -> str:
    """URL pública do bucket para um arquivo enviado ao Supabase Storage."""
    base = current_app.config["SUPABASE_URL"].rstrip("/")
    bucket = current_app.config["SUPABASE_STORAGE_BUCKET"]
    return f"{base}/storage/v1/object/public/{bucket}/{filename}"


def upload_to_storage(filename: str, payload: bytes) -> str:
    """Envia os bytes para o bucket público via API REST do Supabase.

    Retorna a URL pública do objeto. Levanta `UPLOAD_IMAGEM_FALHOU` em
    qualquer falha de rede, autenticação ou resposta inesperada.
    """
    base = current_app.config["SUPABASE_URL"].rstrip("/")
    bucket = current_app.config["SUPABASE_STORAGE_BUCKET"]
    key = current_app.config["SUPABASE_SERVICE_ROLE_KEY"]
    timeout = current_app.config.get("SUPABASE_STORAGE_TIMEOUT", 15)
    url = f"{base}/storage/v1/object/{bucket}/{filename}"
    request = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "image/webp",
            "x-upsert": "false",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status >= 300:
                raise ApiError("UPLOAD_IMAGEM_FALHOU")
    except urllib.error.HTTPError as exc:
        raise ApiError("UPLOAD_IMAGEM_FALHOU") from exc
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as exc:
        raise ApiError("UPLOAD_IMAGEM_FALHOU") from exc
    return public_storage_url(filename)


def _to_webp_bytes(file: FileStorage) -> bytes:
    """Valida a imagem enviada e devolve os bytes WebP redimensionados."""
    if file is None or not file.filename:
        raise ApiError("ARQUIVO_INVALIDO")
    safe_name = secure_filename(file.filename)
    if not safe_name:
        raise ApiError("ARQUIVO_INVALIDO")
    raw = file.read()
    if not raw:
        raise ApiError("ARQUIVO_INVALIDO")
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ApiError("ARQUIVO_INVALIDO") from exc
    if image.format not in ALLOWED_FORMATS:
        raise ApiError("ARQUIVO_INVALIDO")
    image = image.convert("RGB")
    image.thumbnail((MAX_DIMENSION, MAX_DIMENSION))
    buffer = io.BytesIO()
    image.save(buffer, format="WEBP", quality=WEBP_QUALITY, method=6)
    return buffer.getvalue()


def save_product_image(file: FileStorage | None) -> str | None:
    """Processa a imagem e devolve a URL (Storage) ou o caminho relativo (disco)."""
    if file is None or not file.filename:
        return None
    payload = _to_webp_bytes(file)
    filename = f"{uuid.uuid4().hex}.webp"
    if storage_configured():
        return upload_to_storage(filename, payload)
    upload_dir = Path(current_app.config["UPLOAD_DIR"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    destination = upload_dir / filename
    destination.write_bytes(payload)
    return f"/assets/img/produtos/{filename}"
