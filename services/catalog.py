import re
from decimal import Decimal

from psycopg import Error
from psycopg.rows import DictRow

from db.repositories.catalog import (
    find_categories,
    find_license_types,
    find_offers,
)


class CatalogUnavailableError(RuntimeError):
    pass


class CatalogFilterError(ValueError):
    pass


def parse_price(value: str) -> Decimal | None:
    value = value.strip().replace(",", ".")
    if not value:
        return None

    if not re.fullmatch(r"[0-9]{1,10}(\.[0-9]{1,2})?", value):
        raise CatalogFilterError(
            "Введите неотрицательную цену "
            "с точностью до двух знаков после запятой."
        )

    return Decimal(value)


def get_categories() -> list[DictRow]:
    try:
        return find_categories()
    except Error as error:
        raise CatalogUnavailableError(
            "Не удалось загрузить категории. "
            "Проверьте подключение к базе данных."
        ) from error


def get_license_types() -> list[DictRow]:
    try:
        return find_license_types()
    except Error as error:
        raise CatalogUnavailableError(
            "Не удалось загрузить типы лицензий. "
            "Проверьте подключение к базе данных."
        ) from error


def search_catalog(
    search_text: str = "",
    category_id: int | None = None,
    license_type_id: int | None = None,
    min_price_text: str = "",
    max_price_text: str = "",
) -> list[DictRow]:
    min_price = parse_price(min_price_text)
    max_price = parse_price(max_price_text)

    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise CatalogFilterError(
            "Минимальная цена не может быть больше максимальной."
        )

    try:
        return find_offers(
            search_text.strip(),
            category_id,
            license_type_id,
            min_price,
            max_price,
        )
    except Error as error:
        raise CatalogUnavailableError(
            "Не удалось загрузить каталог. "
            "Проверьте подключение к базе данных."
        ) from error
