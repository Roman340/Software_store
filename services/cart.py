from decimal import Decimal
from psycopg import Error
from db.database import transaction
from db.repositories import orders
from services.auth import require_role


class CartError(ValueError):
    pass


class PriceChanged(CartError):
    def __init__(self, rows):
        super().__init__('Цена изменилась. Проверьте новый итог и подтвердите заказ повторно.')
        self.rows = rows


def add_offer(cart, user, offer_id):
    require_role(user, ('customer',))
    if type(offer_id) is not int or offer_id <= 0:
        raise CartError('Некорректный идентификатор предложения.')
    set_quantity(cart, user, offer_id, cart.get(offer_id, 0) + 1)


def set_quantity(cart, user, offer_id, quantity):
    require_role(user, ('customer',))
    if type(offer_id) is not int or offer_id <= 0 or type(quantity) is not int or not 0 <= quantity <= 999:
        raise CartError('Количество должно быть от 0 до 999.')
    if quantity == 0:
        cart.pop(offer_id, None)
    else:
        cart[offer_id] = quantity


def clear_cart(cart, user):
    require_role(user, ('customer',))
    cart.clear()


def quote_rows(conn, cart):
    rows = {r['offer_id']: r for r in orders.cart_offers(conn, sorted(cart))} if cart else {}
    result = []
    for offer_id, quantity in sorted(cart.items()):
        row = dict(rows.get(offer_id, {'offer_id': offer_id, 'product_name': f'Предложение #{offer_id}',
            'license_name': '—', 'price': None, 'active': False, 'available_keys': 0}))
        row['quantity'] = quantity
        result.append(row)
    return result


def get_cart(cart, user):
    try:
        with transaction() as conn:
            require_role(user, ('customer',), conn)
            return quote_rows(conn, cart)
    except Error as error:
        raise CartError('Не удалось загрузить корзину.') from error


def total(rows):
    return sum((r['price'] * r['quantity'] for r in rows if r['price'] is not None), Decimal('0'))


def checkout(cart, user, expected_prices, request_id):
    """Проверки, запись заказа и выдача ключей — одна транзакция."""
    if not cart or any(type(q) is not int or not 1 <= q <= 999 for q in cart.values()):
        raise CartError('Корзина пуста или содержит неверное количество.')
    try:
        with transaction() as conn:
            # Блокируем пользователя, чтобы повтор одного request_id не создал второй заказ.
            user_id = require_role(user, ('customer',), conn, lock=True)
            previous = orders.find_request(conn, user_id, request_id)
            if previous:
                order_id = previous['id']
                return order_id, orders.order_details(conn, user_id, order_id)
            orders.lock_offers(conn, sorted(cart))
            rows = quote_rows(conn, cart)
            for row in rows:
                if not row['active']:
                    raise CartError(f"Предложение недоступно: {row['product_name']}.")
            if any(expected_prices.get(r['offer_id']) != r['price'] for r in rows):
                raise PriceChanged(rows)
            # Блокируем именно свободные ключи; другой заказ не сможет выдать их повторно.
            reserved = {}
            for row in rows:
                offer_id = row['offer_id']
                keys = orders.free_keys(conn, offer_id, row['quantity'])
                if len(keys) != row['quantity']:
                    raise CartError(f"Недостаточно ключей: {row['product_name']} / {row['license_name']}.")
                reserved[offer_id] = [key['id'] for key in keys]
            order_id = orders.insert_order(conn, user_id, request_id)
            for row in rows:
                offer_id = row['offer_id']
                orders.insert_item(conn, order_id, offer_id, row['quantity'], row['price'])
                if orders.issue_keys(conn, order_id, offer_id, reserved[offer_id]) != row['quantity']:
                    raise CartError('Не удалось выдать все ключи. Заказ отменён.')
            details = orders.order_details(conn, user_id, order_id)
            return order_id, details
    except Error as error:
        raise CartError('Ошибка базы при оформлении. Корзина сохранена. Повторите подтверждение без изменения корзины, чтобы проверить результат.') from error
