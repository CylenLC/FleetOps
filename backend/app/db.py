from pathlib import Path

from fastapi import Request
from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


def make_engine(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(URL.create("sqlite", database=str(path)))

    @event.listens_for(engine, "connect")
    def configure(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=10000")
        connection.execute("PRAGMA journal_mode=WAL")

    return engine


def session(request: Request):
    with Session(request.app.state.engine, expire_on_commit=False) as db:
        # Start an actual SQLite transaction for both snapshot reads and locked writes.
        write = request.method in {"POST", "PUT", "PATCH", "DELETE"}
        db.connection().exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
