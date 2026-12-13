import hashlib
import hmac
import secrets

from psycopg import Error
from psycopg.errors import UniqueViolation
from db.repositories.users import create_user, find_user_by_login, find_role

HASH_ITERATIONS = 600_000


class AuthError(RuntimeError):
    pass


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, HASH_ITERATIONS)
    return f'pbkdf2_sha256${HASH_ITERATIONS}${salt.hex()}${digest.hex()}'


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored_hash.split('$')
        iterations = int(iterations)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        if algorithm != 'pbkdf2_sha256' or not 1 <= iterations <= 2_000_000:
            return False
        if len(salt) != 16 or len(expected) != 32:
            return False
        actual = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)
        return hmac.compare_digest(actual, expected)
    except ValueError:
        return False


def register(login: str, password: str, password_repeat: str) -> dict:
    login = login.strip()
    if not 3 <= len(login) <= 50 or '\x00' in login:
        raise AuthError('Логин должен содержать от 3 до 50 допустимых символов.')
    if not 8 <= len(password) <= 128:
        raise AuthError('Пароль должен содержать от 8 до 128 символов.')
    if password != password_repeat:
        raise AuthError('Пароли не совпадают.')
    try:
        return create_user(login, hash_password(password))
    except UniqueViolation as error:
        raise AuthError('Пользователь с таким логином уже существует.') from error
    except Error as error:
        raise AuthError('Не удалось зарегистрироваться. Проверьте подключение к базе.') from error


def authenticate(login: str, password: str) -> dict:
    login = login.strip()
    if not login or not password:
        raise AuthError('Введите логин и пароль.')
    if len(login) > 50 or len(password) > 128 or '\x00' in login:
        raise AuthError('Неверный логин или пароль.')
    try:
        user = find_user_by_login(login)
    except Error as error:
        raise AuthError('Не удалось выполнить вход. Проверьте подключение к базе.') from error
    if user is None or not verify_password(password, user['password_hash']):
        raise AuthError('Неверный логин или пароль.')
    return {key: user[key] for key in ('id', 'login', 'role')}


def require_role(user: dict | None, roles: tuple[str, ...], conn=None, lock=False) -> int:
    """Проверяем роль сеанса, а для операций с БД — также актуальную роль в БД."""
    if not user or user.get('role') not in roles or type(user.get('id')) is not int:
        raise AuthError('Недостаточно прав для этой операции.')
    if conn is not None:
        row = find_role(conn, user['id'], lock)
        if row is None or row['role'] not in roles:
            raise AuthError('Недостаточно прав. Войдите в аккаунт повторно.')
    return user['id']
