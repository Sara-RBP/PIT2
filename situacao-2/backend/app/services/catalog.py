"""Catálogo de produtos e categorias."""

from __future__ import annotations

from typing import Any

import psycopg
from psycopg.errors import ForeignKeyViolation, UniqueViolation

from ..db import fetch_all, fetch_one, get_db
from ..errors import ApiError, invalid
from ..utils import money, slugify


PRODUCT_SELECT = """
select p.*,
       coalesce(
         json_agg(
           json_build_object('id', c.id, 'name', c.name, 'slug', c.slug)
           order by c.name
         ) filter (where c.id is not null),
         '[]'::json
       ) as categories
  from public.products p
  left join public.product_categories pc on pc.product_id = p.id
  left join public.categories c on c.id = pc.category_id
"""


def serialize_product(row: dict, *, include_internal: bool = False) -> dict:
    available = int(row.get("available_quantity") or 0)
    data = {
        "id": str(row["id"]),
        "name": row["name"],
        "slug": row["slug"],
        "description": row["description"],
        "ingredients": row["ingredients"],
        "price_cents": row["price_cents"],
        "price_formatted": money(row["price_cents"]),
        "image_url": row.get("image_url"),
        "available_quantity": available,
        "disponivel": available > 0,
        "esgotado": available <= 0,
        "is_active": row.get("is_active", True),
        "categories": row.get("categories") or [],
    }
    if include_internal:
        data["stock_quantity"] = row.get("stock_quantity")
        data["reserved_quantity"] = row.get("reserved_quantity")
    return data


def serialize_category(row: dict) -> dict:
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "slug": row["slug"],
        "description": row.get("description"),
        "product_count": row.get("product_count"),
    }


def list_categories() -> list[dict]:
    rows = fetch_all(
        """
        select c.id, c.name, c.slug, c.description,
               count(pc.product_id)::int as product_count
          from public.categories c
          left join public.product_categories pc on pc.category_id = c.id
         group by c.id
         order by c.name
        """
    )
    return [serialize_category(row) for row in rows]


def list_products(
    *,
    q: str | None = None,
    category: str | None = None,
    page: int = 1,
    per_page: int = 20,
    include_inactive: bool = False,
    is_active: bool | None = None,
    include_internal: bool = False,
) -> tuple[list[dict], int]:
    where = []
    params: list[Any] = []
    if is_active is not None:
        where.append("p.is_active = %s")
        params.append(is_active)
    elif not include_inactive:
        where.append("p.is_active = true")
    if q:
        where.append(
            "lower(translate(p.name, 'áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ', "
            "'aaaaaeeeeiiiiooooouuuucAAAAAEEEEIIIIOOOOOUUUUC')) like %s"
        )
        normalized = q.lower().strip()
        params.append(f"%{normalized}%")
    if category:
        where.append("exists (select 1 from public.product_categories pc2 join public.categories c2 on c2.id = pc2.category_id where pc2.product_id = p.id and c2.slug = %s)")
        params.append(category)
    clause = (" where " + " and ".join(where)) if where else ""
    count = fetch_one(f"select count(*)::int as total from public.products p{clause}", params)
    offset = (page - 1) * per_page
    rows = fetch_all(
        PRODUCT_SELECT
        + clause
        + " group by p.id order by p.name limit %s offset %s",
        [*params, per_page, offset],
    )
    return [serialize_product(row, include_internal=include_internal) for row in rows], int(count["total"] if count else 0)


def get_product_by_slug(slug: str, *, include_inactive: bool = False, include_internal: bool = False) -> dict:
    clause = "" if include_inactive else " and p.is_active = true"
    row = fetch_one(
        PRODUCT_SELECT + " where p.slug = %s" + clause + " group by p.id",
        [slug],
    )
    if not row:
        raise ApiError("PRODUTO_NAO_ENCONTRADO")
    return serialize_product(row, include_internal=include_internal)


def get_product_row(product_id: str) -> dict | None:
    return fetch_one("select * from public.products where id = %s", [product_id])


def get_product_by_id(product_id: str, *, include_inactive: bool = True) -> dict:
    clause = "" if include_inactive else " and p.is_active = true"
    row = fetch_one(
        PRODUCT_SELECT + " where p.id = %s" + clause + " group by p.id",
        [product_id],
    )
    if not row:
        raise ApiError("PRODUTO_NAO_ENCONTRADO")
    return serialize_product(row, include_internal=True)


def get_products_for_checkout(items: list[dict]) -> dict[str, dict]:
    ids = [item["product_id"] for item in items]
    rows = fetch_all("select * from public.products where id = any(%s::uuid[])", [ids])
    return {str(row["id"]): row for row in rows}


def _validate_categories(category_ids: list[str]) -> None:
    rows = fetch_all("select id from public.categories where id = any(%s::uuid[])", [category_ids])
    found = {str(row["id"]) for row in rows}
    missing = [cid for cid in category_ids if cid not in found]
    if missing:
        raise invalid("category_ids", "Uma ou mais categorias não existem.")


def create_product(data: dict) -> dict:
    _validate_categories(data["category_ids"])
    slug = data.get("slug") or slugify(data["name"])
    try:
        with get_db().transaction():
            with get_db().cursor() as cur:
                cur.execute(
                    """
                    insert into public.products
                      (name, slug, description, ingredients, price_cents, stock_quantity, image_url, is_active)
                    values (%s, %s, %s, %s, %s, %s, %s, %s)
                    returning id
                    """,
                    (
                        data["name"],
                        slug,
                        data["description"],
                        data["ingredients"],
                        data["price_cents"],
                        data["stock_quantity"],
                        data.get("image_url"),
                        data.get("is_active", True),
                    ),
                )
                product_id = str(cur.fetchone()["id"])
                for category_id in data["category_ids"]:
                    cur.execute(
                        "insert into public.product_categories (product_id, category_id) values (%s, %s)",
                        (product_id, category_id),
                    )
                if data["stock_quantity"] > 0:
                    cur.execute(
                        """
                        insert into public.inventory_movements
                          (product_id, movement_type, quantity, stock_after, note)
                        values (%s, 'ajuste', %s, %s, 'Estoque inicial do cadastro')
                        """,
                        (product_id, data["stock_quantity"], data["stock_quantity"]),
                    )
    except UniqueViolation:
        raise invalid("slug", "Já existe um produto com este slug.")
    return get_product_by_slug(slug, include_inactive=True, include_internal=True)


def update_product(product_id: str, data: dict, admin_user_id: str | None = None) -> dict:
    if "category_ids" in data:
        _validate_categories(data["category_ids"])
    stock_target = data.get("stock_quantity")
    fields = []
    values: list[Any] = []
    for column in ("name", "slug", "description", "ingredients", "price_cents", "image_url", "is_active"):
        if column in data:
            fields.append(f"{column} = %s")
            values.append(data[column])
    try:
        with get_db().transaction():
            with get_db().cursor() as cur:
                cur.execute("select * from public.products where id = %s for update", [product_id])
                current = cur.fetchone()
                if not current:
                    raise ApiError("PRODUTO_NAO_ENCONTRADO")
                if stock_target is not None:
                    if stock_target < current["reserved_quantity"]:
                        raise ApiError(
                            "ESTOQUE_INSUFICIENTE",
                            message="O estoque não pode ficar abaixo das reservas ativas.",
                        )
                    difference = stock_target - current["stock_quantity"]
                    if difference:
                        fields.append("stock_quantity = %s")
                        values.append(stock_target)
                if fields:
                    cur.execute(
                        f"update public.products set {', '.join(fields)} where id = %s returning slug",
                        [*values, product_id],
                    )
                    row = cur.fetchone()
                    if not row:
                        raise ApiError("PRODUTO_NAO_ENCONTRADO")
                    slug = row["slug"]
                else:
                    slug = current["slug"]
                if stock_target is not None and difference:
                    cur.execute(
                        """
                        insert into public.inventory_movements
                          (product_id, movement_type, quantity, stock_after, admin_user_id, note)
                        values (%s, 'ajuste', %s, %s, %s, 'Ajuste pelo cadastro do produto')
                        """,
                        (product_id, abs(difference), stock_target, admin_user_id),
                    )
                if "category_ids" in data:
                    cur.execute("delete from public.product_categories where product_id = %s", [product_id])
                    for category_id in data["category_ids"]:
                        cur.execute(
                            "insert into public.product_categories (product_id, category_id) values (%s, %s)",
                            (product_id, category_id),
                        )
    except UniqueViolation:
        raise invalid("slug", "Já existe um produto com este slug.")
    except ForeignKeyViolation:
        raise invalid("category_ids", "Uma ou mais categorias não existem.")
    return get_product_by_slug(slug, include_inactive=True, include_internal=True)


def create_category(data: dict) -> dict:
    name = data["name"]
    slug = data.get("slug") or slugify(name)
    try:
        row = fetch_one(
            "insert into public.categories (name, slug, description) values (%s, %s, %s) returning *",
            [name, slug, data.get("description")],
        )
    except UniqueViolation:
        raise invalid("name", "Já existe uma categoria com este nome ou slug.")
    return serialize_category(row)


def update_category(category_id: str, data: dict) -> dict:
    fields = []
    values: list[Any] = []
    for column in ("name", "slug", "description"):
        if column in data:
            fields.append(f"{column} = %s")
            values.append(data[column])
    if not fields:
        row = fetch_one("select * from public.categories where id = %s", [category_id])
    else:
        try:
            row = fetch_one(
                f"update public.categories set {', '.join(fields)} where id = %s returning *",
                [*values, category_id],
            )
        except UniqueViolation:
            raise invalid("name", "Já existe uma categoria com este nome ou slug.")
    if not row:
        raise ApiError("NAO_ENCONTRADO", message="Categoria não encontrada.")
    return serialize_category(row)


def delete_category(category_id: str) -> None:
    linked = fetch_one(
        "select count(*)::int as total from public.product_categories where category_id = %s",
        [category_id],
    )
    if linked and linked["total"]:
        raise invalid("category_id", "Remova a categoria dos produtos antes de excluí-la.")
    row = fetch_one("delete from public.categories where id = %s returning id", [category_id])
    if not row:
        raise ApiError("NAO_ENCONTRADO", message="Categoria não encontrada.")


def deactivate_product(product_id: str) -> None:
    row = fetch_one(
        "update public.products set is_active = false where id = %s returning id",
        [product_id],
    )
    if not row:
        raise ApiError("PRODUTO_NAO_ENCONTRADO")


def adjust_stock(product_id: str, movement: dict, admin_user_id: str) -> dict:
    with get_db().transaction():
        with get_db().cursor() as cur:
            cur.execute("select * from public.products where id = %s for update", [product_id])
            product = cur.fetchone()
            if not product:
                raise ApiError("PRODUTO_NAO_ENCONTRADO")
            quantity = movement["quantity"]
            if movement["movement_type"] == "reposicao":
                delta = quantity
                movement_type = "reposicao"
            else:
                delta = quantity if movement["direction"] == "entrada" else -quantity
                movement_type = "ajuste"
            new_stock = product["stock_quantity"] + delta
            if new_stock < 0 or new_stock < product["reserved_quantity"]:
                raise ApiError("ESTOQUE_INSUFICIENTE")
            cur.execute(
                "update public.products set stock_quantity = %s where id = %s",
                (new_stock, product_id),
            )
            cur.execute(
                """
                insert into public.inventory_movements
                  (product_id, movement_type, quantity, stock_after, admin_user_id, note)
                values (%s, %s, %s, %s, %s, %s)
                """,
                (product_id, movement_type, quantity, new_stock, admin_user_id, movement["note"]),
            )
            cur.execute("select * from public.products where id = %s", [product_id])
            row = cur.fetchone()
    return {
        "product_id": str(row["id"]),
        "stock_quantity": row["stock_quantity"],
        "reserved_quantity": row["reserved_quantity"],
        "available_quantity": row["available_quantity"],
        "movement": {
            "type": movement_type,
            "quantity": quantity,
            "stock_after": new_stock,
        },
    }
