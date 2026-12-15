def categories(conn):
    return conn.execute('SELECT id,name FROM categories ORDER BY name').fetchall()


def license_types(conn):
    return conn.execute('SELECT id,name FROM license_types ORDER BY name').fetchall()


def products(conn):
    return conn.execute('''SELECT p.*, c.name AS category_name FROM products p JOIN categories c ON c.id=p.category_id
        ORDER BY p.name,p.id''').fetchall()


def save_product(conn, product_id, data):
    values = tuple(data[k] for k in ('category_id','name','version','developer','description','is_active'))
    if product_id is None:
        product_id = conn.execute('''INSERT INTO products
            (category_id,name,version,developer,description,is_active) VALUES (%s,%s,%s,%s,%s,%s)
            RETURNING id''', values).fetchone()['id']
    else:
        if not conn.execute('''UPDATE products SET category_id=%s,name=%s,version=%s,
            developer=%s,description=%s,is_active=%s WHERE id=%s''', (*values,product_id)).rowcount:
            return None
    return product_id


def offers(conn, product_id):
    return conn.execute('''SELECT o.*,lt.name AS license_name FROM offers o
        JOIN license_types lt ON lt.id=o.license_type_id WHERE o.product_id=%s ORDER BY lt.name''',
        (product_id,)).fetchall()


def save_offer(conn, product_id, offer_id, license_id, price, active):

    if not conn.execute('SELECT id FROM products WHERE id=%s FOR UPDATE',(product_id,)).fetchone():
        return False
    if offer_id is None:
        conn.execute('''INSERT INTO offers (product_id,license_type_id,price,is_active)
            VALUES (%s,%s,%s,%s)''',(product_id,license_id,price,active))
        return True

    return bool(conn.execute('''UPDATE offers SET price=%s,is_active=%s
        WHERE id=%s AND product_id=%s AND license_type_id=%s''',
        (price,active,offer_id,product_id,license_id)).rowcount)


def save_category(conn, category_id, name):
    if category_id is None:
        conn.execute('INSERT INTO categories (name) VALUES (%s)',(name,))
        return True
    return bool(conn.execute('UPDATE categories SET name=%s WHERE id=%s',(name,category_id)).rowcount)


def delete_category(conn, category_id):
    return bool(conn.execute('DELETE FROM categories WHERE id=%s',(category_id,)).rowcount)


def keys(conn, offer_id):
    return conn.execute('SELECT id,code,order_id FROM license_keys WHERE offer_id=%s ORDER BY id',(offer_id,)).fetchall()


def add_key(conn, offer_id, code):
    conn.execute('INSERT INTO license_keys (offer_id,code) VALUES (%s,%s)',(offer_id,code))


def sales(conn, start, end):
    return conn.execute('''SELECT p.name AS product_name, sum(i.quantity) AS quantity,
        sum(i.quantity*i.unit_price) AS revenue FROM orders ord
        JOIN order_items i ON i.order_id=ord.id JOIN offers o ON o.id=i.offer_id
        JOIN products p ON p.id=o.product_id
        WHERE ord.created_at >= %s::date AND ord.created_at < (%s::date + 1)
        GROUP BY p.id,p.name ORDER BY revenue DESC,p.name''',(start,end)).fetchall()
