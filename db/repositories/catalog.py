from decimal import Decimal

from psycopg.rows import DictRow

from db.database import transaction


def find_categories() -> list[DictRow]:
    with transaction() as conn:
        return conn.execute(
            """
            SELECT id, name
            FROM categories
            ORDER BY name
            """
        ).fetchall()


def find_license_types() -> list[DictRow]:
    with transaction() as conn:
        return conn.execute(
            """
            SELECT id, name
            FROM license_types
            ORDER BY name
            """
        ).fetchall()


def find_offers(
    search_text: str,
    category_id: int | None = None,
    license_type_id: int | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> list[DictRow]:
    with transaction() as conn:
        return conn.execute(
            """
            SELECT o.id AS offer_id,
                   p.name AS product_name,
                   p.version,
                   p.developer,
                   p.description,
                   c.name AS category_name,
                   lt.name AS license_name,
                   o.price,
                   sr.min_windows_version,
                   sr.min_ram_mb,
                   sr.min_disk_mb,
                   (
                       SELECT count(*)
                       FROM license_keys AS lk
                       WHERE lk.offer_id = o.id
                         AND lk.order_id IS NULL
                   ) AS available_keys
            FROM offers AS o
            JOIN products AS p ON p.id = o.product_id
            JOIN categories AS c ON c.id = p.category_id
            JOIN license_types AS lt ON lt.id = o.license_type_id
            LEFT JOIN system_requirements AS sr
                ON sr.product_id = p.id
            WHERE p.is_active
              AND o.is_active
              AND strpos(lower(p.name), lower(%s)) > 0
              AND (%s::bigint IS NULL OR p.category_id = %s)
              AND (%s::bigint IS NULL OR o.license_type_id = %s)
              AND (%s::numeric IS NULL OR o.price >= %s)
              AND (%s::numeric IS NULL OR o.price <= %s)
            ORDER BY p.name, lt.name, o.id
            """,
            (
                search_text,
                category_id, category_id,
                license_type_id, license_type_id,
                min_price, min_price,
                max_price, max_price,
            ),
        ).fetchall()
