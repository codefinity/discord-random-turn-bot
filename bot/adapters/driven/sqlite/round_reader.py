"""Reads rounds with plain SQL (driven adapter for the RoundReader port: the read side).

It has a connection of its own, which cannot write: the queries never change
anything, and the write side (adapters/driven/sqlalchemy/) owns every change.
"""

from pathlib import Path
from typing import Self

import aiosqlite

from bot.core.ports.driven.round_reader import RoundReader
from bot.core.ports.driving.queries.turns import RoundView

# One statement, so the round and its turns come from the same snapshot even
# while the write side is changing them. A round with no turns gives one row,
# with NULL turn columns.
_ROUND_WITH_TURNS = """
    SELECT r.voice_channel_id, t.member_id, t.done
    FROM rounds AS r
    LEFT JOIN turns AS t ON t.round_id = r.round_id
    WHERE r.round_id = ?
    ORDER BY t.position
"""


class SqliteRoundReader(RoundReader):
    def __init__(self, connection: aiosqlite.Connection) -> None:
        self._db = connection

    @classmethod
    async def open(cls, path: Path | str) -> Self:
        """Open the database file, which schema.create_schema must have created."""
        connection = await aiosqlite.connect(path)
        try:
            # Any statement that would change the database now fails.
            await connection.execute("PRAGMA query_only = ON")
        except BaseException:
            await connection.close()
            raise
        return cls(connection)

    async def close(self) -> None:
        await self._db.close()

    async def get(self, round_id: int) -> RoundView | None:
        async with self._db.execute(_ROUND_WITH_TURNS, (round_id,)) as cursor:
            rows = await cursor.fetchall()
        if not rows:
            return None

        voice_channel_id = rows[0][0]
        turns = [(member_id, bool(done)) for _, member_id, done in rows if member_id is not None]
        return RoundView(
            round_id=round_id,
            voice_channel_id=voice_channel_id,
            current_id=next((member_id for member_id, done in turns if not done), None),
            done_ids=tuple(member_id for member_id, done in turns if done),
        )
