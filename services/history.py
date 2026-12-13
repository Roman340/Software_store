from psycopg import Error
from db.database import transaction
from db.repositories import orders
from services.auth import require_role


class HistoryError(ValueError):
    pass


def get_orders(user):
    try:
        with transaction() as conn:
            user_id = require_role(user, ('customer',), conn)
            return orders.history(conn, user_id)
    except Error as error:
        raise HistoryError('Не удалось загрузить историю покупок.') from error


def get_order(user, order_id):
    try:
        with transaction() as conn:
            user_id = require_role(user, ('customer',), conn)
            rows = orders.order_details(conn, user_id, order_id)
            if not rows:
                raise HistoryError('Заказ не найден или недоступен.')
            return rows
    except Error as error:
        raise HistoryError('Не удалось загрузить заказ.') from error
