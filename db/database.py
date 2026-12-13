"""Подключение к PostgreSQL и границы транзакций."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg.rows import DictRow, dict_row


ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
POSTGRES_PARAMETERS = {
    "PGHOST": "host",
    "PGPORT": "port",
    "PGDATABASE": "dbname",
    "PGUSER": "user",
    "PGPASSWORD": "password",
}


@contextmanager
def transaction() -> Iterator[psycopg.Connection[DictRow]]:
    settings = {**dotenv_values(ENV_FILE, interpolate=False), **os.environ}
    dsn = settings.get("DATABASE_URL") or ""
    parameters = {}
    if not dsn:
        for variable, parameter in POSTGRES_PARAMETERS.items():
            value = settings.get(variable)
            if value is not None:
                parameters[parameter] = value

    with psycopg.connect(dsn, connect_timeout=5, row_factory=dict_row, **parameters) as conn:
        yield conn
