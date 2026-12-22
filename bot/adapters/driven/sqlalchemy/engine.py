"""Connects the write side to the SQLite database."""

from pathlib import Path
from typing import Any

from sqlalchemy import URL, event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

# How long a transaction waits for another to release the write lock. Each
# holds it for a few milliseconds; this is only a ceiling.
BUSY_TIMEOUT_SECONDS = 10.0


def create_sqlite_engine(path: Path) -> AsyncEngine:
    """Return an engine whose transactions on the database file run one at a time.

    The file must already exist: adapters/driven/sqlite/schema.py creates it.
    """
    engine = create_async_engine(
        URL.create("sqlite+aiosqlite", database=str(path)),
        connect_args={"timeout": BUSY_TIMEOUT_SECONDS},
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _on_connect(dbapi_connection: Any, _connection_record: Any) -> None:
        # Stop the driver from starting transactions itself, so that _on_begin
        # can. With no transaction open, the PRAGMA takes effect: SQLite
        # ignores it inside one.
        dbapi_connection.isolation_level = None
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.close()

    @event.listens_for(engine.sync_engine, "begin")
    def _on_begin(connection: Any) -> None:
        # Take the write lock when the transaction starts, before it reads.
        # discord.py handles clicks concurrently, and two clicks on one panel
        # that both read the round before either saved it would both pick
        # from the same state. With the lock taken first, the second waits
        # and then reads what the first saved. On Postgres, the FOR UPDATE in
        # SqlAlchemyRoundRepository.get does this job instead.
        connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine
