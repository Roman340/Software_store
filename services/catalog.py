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
    """Каталог не удалось загрузить из базы данных."""


class CatalogFilterError(ValueError):
    """Некорректное значение фильтра каталога."""


class CompatibilityError(ValueError):
    """Некорректные данные компьютера."""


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


def check_compatibility(
    offer: dict,
    windows_version: int | None,
    ram_mb: int,
    disk_mb: int,
) -> tuple[list[str], list[str]]:
    """Возвращает списки невыполненных и неизвестных требований."""
    if windows_version not in (7, 8, 10, 11):
        raise CompatibilityError("Выберите версию Windows.")
    if ram_mb <= 0:
        raise CompatibilityError("Укажите объём ОЗУ больше нуля.")
    if disk_mb < 0:
        raise CompatibilityError("Свободное место не может быть отрицательным.")

    failed = []
    unknown = []

    required_windows = offer["min_windows_version"]
    required_ram = offer["min_ram_mb"]
    required_disk = offer["min_disk_mb"]

    if required_windows is None:
        unknown.append("Версия Windows")
    elif windows_version < required_windows:
        failed.append(f"Требуется Windows {required_windows} или новее.")

    if required_ram is None:
        unknown.append("Объём ОЗУ")
    elif ram_mb < required_ram:
        failed.append(
            f"ОЗУ: требуется {required_ram} МБ, указано {ram_mb} МБ."
        )

    if required_disk is None:
        unknown.append("Свободное место на диске")
    elif disk_mb < required_disk:
        failed.append(
            f"Диск: требуется {required_disk} МБ, указано {disk_mb} МБ."
        )

    return failed, unknown
