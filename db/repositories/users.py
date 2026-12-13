from db.database import transaction


def find_user_by_login(login: str):
    with transaction() as conn:
        return conn.execute('''SELECT id, login, password_hash, role
            FROM users WHERE lower(login) = lower(%s)''', (login,)).fetchone()


def create_user(login: str, password_hash: str):
    with transaction() as conn:
        return conn.execute('''INSERT INTO users (login, password_hash, role)
            VALUES (%s, %s, 'customer') RETURNING id, login, role''',
            (login, password_hash)).fetchone()


def find_role(conn, user_id: int, lock: bool = False):
    # Два фиксированных запроса, без подстановки пользовательского текста.
    sql = 'SELECT role FROM users WHERE id = %s'
    if lock:
        sql += ' FOR UPDATE'
    return conn.execute(sql, (user_id,)).fetchone()
