import os
import re
from pathlib import Path
from typing import Any, Mapping

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Connection, Engine, URL, make_url


def load_env_file() -> None:
    app_dir = Path(__file__).resolve().parents[1]
    backend_dir = app_dir.parent
    project_dir = backend_dir.parent

    for env_path in (
        backend_dir / ".env.local",
        app_dir / ".env",
        backend_dir / ".env",
        project_dir / ".env",
    ):
        if not env_path.is_file():
            continue
        with env_path.open("r", encoding="utf-8") as env_file:
            for line in env_file:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip("'").strip('"')
                if key:
                    os.environ.setdefault(key, value)


def get_database_url() -> str:
    load_env_file()
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if database_url:
        url = make_url(database_url)
        if url.drivername in {"postgres", "postgresql"}:
            url = url.set(drivername="postgresql+psycopg2")
        return url.render_as_string(hide_password=False)

    return URL.create(
        drivername="postgresql+psycopg2",
        username=os.environ.get("PGUSER", "postgres"),
        password=os.environ.get("PGPASSWORD", ""),
        host=os.environ.get("PGHOST", "localhost"),
        port=int(os.environ.get("PGPORT", "5432")),
        database=os.environ.get("PGDATABASE", "careertwin_db"),
    ).render_as_string(hide_password=False)


_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(get_database_url(), pool_pre_ping=True)
    return _engine


class DatabaseResult:
    def __init__(self, result: Any):
        self._result = result

    def fetchone(self):
        row = self._result.fetchone()
        return row._mapping if row is not None else None

    def fetchall(self):
        return [row._mapping for row in self._result.fetchall()]

    @property
    def rowcount(self) -> int:
        return self._result.rowcount

    def __iter__(self):
        return iter(self.fetchall())


class DatabaseConnection:
    _positional_placeholder = re.compile(r"\?|%s")

    def __init__(self, connection: Connection):
        self._connection = connection

    @classmethod
    def _bind_query(cls, query: str, params: Any) -> tuple[str, Any]:
        if params is None or isinstance(params, Mapping):
            return query, params or {}

        values = tuple(params)
        index = 0

        def replace_placeholder(_match):
            nonlocal index
            name = f"p{index}"
            index += 1
            return f":{name}"

        statement = cls._positional_placeholder.sub(replace_placeholder, query)
        if index != len(values):
            raise ValueError(
                f"SQL has {index} placeholders but received {len(values)} parameters."
            )
        return statement, {f"p{i}": value for i, value in enumerate(values)}

    def execute(self, query: str, params: Any = None) -> DatabaseResult:
        statement, values = self._bind_query(query, params)
        result = self._connection.execute(text(statement), values)
        return DatabaseResult(result)

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def has_table(self, table_name: str) -> bool:
        return inspect(self._connection).has_table(table_name)

    def close(self) -> None:
        self._connection.close()

    def __enter__(self):
        if self._connection.closed:
            raise RuntimeError("Cannot use a closed database connection.")
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        transaction = self._connection.get_transaction()
        if transaction is not None and transaction.is_active:
            if exc_type is None:
                transaction.commit()
            else:
                transaction.rollback()
        return False


def get_database_connection() -> DatabaseConnection:
    return DatabaseConnection(get_engine().connect())
