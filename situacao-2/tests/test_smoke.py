"""Testes de fumaça: aplicação, configuração pública e catálogo."""

from __future__ import annotations


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == "ok"


def test_public_store_settings(client):
    response = client.get("/api/v1/store/public")
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["store_name"] == "Sara Cupcakes"
    assert data["city"] == "Araucária"
    assert data["state"] == "PR"
    assert data["ibge_code"] == "4101804"
    assert data["delivery_fee_cents"] == 800
    assert len(data["business_hours"]) == 7
    assert data["business_hours"][0]["is_open"] is False
    assert data["business_hours"][1]["open_time"] == "09:00"
    assert data["pix"]["key"] == "chave-pix-exemplo@exemplo.com"


def test_products_include_sold_out_without_internal_stock(client):
    response = client.get("/api/v1/products")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["meta"]["total"] == 5
    sold_out = next(item for item in payload["data"] if item["slug"] == "sem-gluten-de-limao")
    assert sold_out["esgotado"] is True
    assert sold_out["disponivel"] is False
    assert sold_out["available_quantity"] == 0
    assert "reserved_quantity" not in sold_out
    assert "stock_quantity" not in sold_out


def test_product_filters_and_detail(client):
    by_category = client.get("/api/v1/products?category=vegano").get_json()
    assert [item["slug"] for item in by_category["data"]] == ["vegano-de-coco"]

    search = client.get("/api/v1/products?q=chocolate").get_json()
    assert [item["slug"] for item in search["data"]] == ["chocolate-belga"]

    detail = client.get("/api/v1/products/red-velvet")
    assert detail.status_code == 200
    assert detail.get_json()["data"]["price_cents"] == 1200

    missing = client.get("/api/v1/products/nao-existe")
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "PRODUTO_NAO_ENCONTRADO"


def test_categories(client):
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    categories = response.get_json()["data"]
    assert {item["slug"] for item in categories} == {
        "tradicional",
        "premium",
        "vegano",
        "sem-gluten",
    }
    assert all(isinstance(item["id"], str) for item in categories)


def test_api_404_and_405_are_json(client):
    missing = client.get("/api/v1/nao-existe")
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "NAO_ENCONTRADO"

    wrong_method = client.delete("/api/v1/products")
    assert wrong_method.status_code == 405
    assert wrong_method.get_json()["error"]["code"] == "METODO_NAO_PERMITIDO"


def test_security_headers(client):
    response = client.get("/api/v1/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in response.headers


def test_serve_frontend_flag_disables_pages(database_url):
    """Com SERVE_FRONTEND=0 o app responde apenas /api/v1/* (back-end dedicado)."""
    from app import create_app

    application = create_app(
        overrides={
            "TESTING": True,
            "DATABASE_URL": database_url,
            "SECRET_KEY": "test-secret",
            "RATELIMIT_ENABLED": False,
            "SERVE_FRONTEND": False,
        }
    )
    client = application.test_client()
    assert client.get("/").status_code == 404
    assert client.get("/carrinho").status_code == 404
    assert client.get("/admin/login").status_code == 404
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.get_json()["data"]["status"] == "ok"
