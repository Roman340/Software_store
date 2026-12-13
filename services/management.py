from psycopg import Error
from psycopg.errors import UniqueViolation, ForeignKeyViolation
from db.database import transaction
from db.repositories import management as repo
from services.auth import require_role
from services.catalog import parse_price, CatalogFilterError


class ManagementError(ValueError):
    pass


def _run(user, operation, *args, duplicate='Такая запись уже существует.', foreign='Связанная запись не найдена или используется.'):
    try:
        with transaction() as conn:
            require_role(user, ('manager','admin'), conn, lock=True)
            return operation(conn,*args)
    except UniqueViolation as error:
        raise ManagementError(duplicate) from error
    except ForeignKeyViolation as error:
        raise ManagementError(foreign) from error
    except Error as error:
        raise ManagementError('Не удалось выполнить операцию с базой данных.') from error


def get_categories(user):
    return _run(user,repo.categories)


def get_license_types(user):
    return _run(user,repo.license_types)


def get_products(user):
    return _run(user,repo.products)


def get_offers(user,product_id):
    return _run(user,repo.offers,product_id)


def save_product(user,product_id,data):
    require_role(user, ('manager','admin'))
    data = dict(data)
    for key in ('name','version','developer','description'):
        data[key] = data[key].strip()
    if not all(data[k] for k in ('name','version','developer')) or data['category_id'] is None:
        raise ManagementError('Заполните название, версию, разработчика и категорию.')
    if data['min_windows_version'] not in (None,10,11):
        raise ManagementError('Минимальная Windows: 10, 11 или не указана.')
    for key in ('min_ram_mb','min_disk_mb'):
        value = data[key]
        if value is not None and (type(value) is not int or not 1 <= value <= 2147483647):
            raise ManagementError('Требования должны быть положительными целыми числами.')
    result = _run(user,repo.save_product,product_id,data)
    if result is None:
        raise ManagementError('Программа не найдена.')
    return result


def save_offer(user,product_id,offer_id,license_id,price_text,active):
    require_role(user, ('manager','admin'))
    try:
        price = parse_price(price_text)
    except CatalogFilterError as error:
        raise ManagementError(str(error)) from error
    if price is None or license_id is None:
        raise ManagementError('Укажите тип лицензии и цену.')
    if not _run(user,repo.save_offer,product_id,offer_id,license_id,price,active,
                duplicate='Предложение с таким типом лицензии уже существует.'):
        raise ManagementError('Предложение или программа не найдены.')


def save_category(user,category_id,name):
    require_role(user, ('manager','admin'))
    if not name.strip():
        raise ManagementError('Введите название категории.')
    if not _run(user,repo.save_category,category_id,name.strip(),duplicate='Категория уже существует.'):
        raise ManagementError('Категория не найдена.')


def delete_category(user,category_id):
    if not _run(user,repo.delete_category,category_id,foreign='Нельзя удалить категорию, к которой привязаны программы.'):
        raise ManagementError('Категория не найдена.')


def get_keys(user,offer_id):
    return _run(user,repo.keys,offer_id)


def add_key(user,offer_id,code):
    require_role(user, ('manager','admin'))
    if not code.strip() or offer_id is None:
        raise ManagementError('Выберите предложение и введите ключ.')
    _run(user,repo.add_key,offer_id,code.strip(),duplicate='Такой лицензионный ключ уже существует.')


def sales_report(user,start,end):
    require_role(user, ('manager','admin'))
    if start > end:
        raise ManagementError('Начало периода не может быть позже окончания.')
    return _run(user,repo.sales,start,end)
