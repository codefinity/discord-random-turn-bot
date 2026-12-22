"""Creates the SQLite database, which both the write side and the read side use."""

from pathlib import Path

import aiosqlite

SCHEMA_PATH = Path(__file__).with_name("dbscript.sql")


async def create_schema(path: Path) -> None:
    """Create the database file and its tables if they don't exist.

    It also puts the database in WAL mode, which SQLite remembers in the file.
    The two sides use separate connections, and in WAL mode the read side can
    read while the write side writes.
    """
    async with aiosqlite.connect(path) as db:
        await db.execute("PRAGMA journal_mode = WAL")
        await db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
