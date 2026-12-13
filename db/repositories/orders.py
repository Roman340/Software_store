"""SQL для корзины и заказов. Соединение передаётся из сервиса."""


def cart_offers(conn, ids):
    return conn.execute('''SELECT o.id AS offer_id, p.name AS product_name,
        lt.name AS license_name, o.price, (p.is_active AND o.is_active) AS active,
        (SELECT count(*) FROM license_keys k WHERE k.offer_id=o.id
            AND k.order_id IS NULL) AS available_keys
        FROM offers o JOIN products p ON p.id=o.product_id
        JOIN license_types lt ON lt.id=o.license_type_id
        WHERE o.id = ANY(%s) ORDER BY o.id''', (ids,)).fetchall()


def lock_offers(conn, ids):
    # Сначала программы, затем предложения; порядок одинаков для покупателей.
    conn.execute('''SELECT id FROM products WHERE id IN
        (SELECT product_id FROM offers WHERE id = ANY(%s))
        ORDER BY id FOR UPDATE''', (ids,)).fetchall()
    conn.execute('SELECT id FROM offers WHERE id = ANY(%s) ORDER BY id FOR UPDATE',
                 (ids,)).fetchall()


def free_keys(conn, offer_id, quantity):
    return conn.execute('''SELECT id, code FROM license_keys
        WHERE offer_id=%s AND order_id IS NULL ORDER BY id LIMIT %s FOR UPDATE''',
        (offer_id, quantity)).fetchall()


def find_request(conn, user_id, request_id):
    return conn.execute('SELECT id FROM orders WHERE user_id=%s AND request_id=%s',
                        (user_id, request_id)).fetchone()


def insert_order(conn, user_id, request_id):
    return conn.execute('INSERT INTO orders (user_id, request_id) VALUES (%s,%s) RETURNING id',
                        (user_id, request_id)).fetchone()['id']


def insert_item(conn, order_id, offer_id, quantity, price):
    conn.execute('''INSERT INTO order_items (order_id, offer_id, quantity, unit_price)
        VALUES (%s,%s,%s,%s)''', (order_id, offer_id, quantity, price))


def issue_keys(conn, order_id, offer_id, ids):
    return conn.execute('''UPDATE license_keys SET order_id=%s
        WHERE offer_id=%s AND id=ANY(%s) AND order_id IS NULL''',
        (order_id, offer_id, ids)).rowcount


def history(conn, user_id):
    return conn.execute('''SELECT o.id, o.created_at, sum(i.quantity*i.unit_price) AS total
        FROM orders o JOIN order_items i ON i.order_id=o.id
        WHERE o.user_id=%s GROUP BY o.id ORDER BY o.created_at DESC,o.id DESC''',
        (user_id,)).fetchall()


def order_details(conn, user_id, order_id):
    return conn.execute('''SELECT i.offer_id, p.name AS product_name, lt.name AS license_name,
        i.quantity, i.unit_price,
        ARRAY(SELECT k.code FROM license_keys k WHERE k.order_id=i.order_id
            AND k.offer_id=i.offer_id ORDER BY k.id) AS codes
        FROM orders ord JOIN order_items i ON i.order_id=ord.id
        JOIN offers o ON o.id=i.offer_id JOIN products p ON p.id=o.product_id
        JOIN license_types lt ON lt.id=o.license_type_id
        WHERE ord.user_id=%s AND ord.id=%s ORDER BY i.offer_id''',
        (user_id, order_id)).fetchall()
