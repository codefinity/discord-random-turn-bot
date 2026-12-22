"""Stores rounds with SQLAlchemy's ORM (driven adapter for the UnitOfWork and
RoundRepository ports: the write side).

Each unit of work is one AsyncSession, and so one transaction. The repository
loads ORM records and hands the core Round entities, and copies the entities'
changes back onto the records when a command saves them.
"""

from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from bot.adapters.driven.sqlalchemy.records import RoundRecord, TurnRecord
from bot.core.domain.round import Round
from bot.core.ports.driven.round_repository import RoundRepository
from bot.core.ports.driven.unit_of_work import UnitOfWork, UnitOfWorkFactory


class SqlAlchemyRoundRepository(RoundRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        # The records behind the rounds this repository handed out, for save().
        # The session's identity map holds records only weakly, so without
        # these, save() would have to load them again.
        self._records: dict[int, RoundRecord] = {}

    async def add(self, round_: Round) -> None:
        record = RoundRecord(
            round_id=round_.round_id,
            guild_id=round_.guild_id,
            voice_channel_id=round_.voice_channel_id,
            turns=[
                TurnRecord(member_id=member_id, position=position, done=done)
                for member_id, position, done in _turns_of(round_)
            ],
        )
        self._session.add(record)
        self._records[round_.round_id] = record

    async def get(self, round_id: int) -> Round | None:
        # FOR UPDATE locks the row on databases that have it, such as Postgres.
        # SQLite has not, and SQLAlchemy leaves it out there: the BEGIN
        # IMMEDIATE that starts every transaction (engine.py) does that job.
        record = await self._session.get(RoundRecord, round_id, with_for_update=True)
        if record is None:
            return None
        self._records[round_id] = record
        return _to_round(record)

    async def save(self, round_: Round) -> None:
        record = self._records.get(round_.round_id)
        if record is None:
            raise LookupError(f"Round {round_.round_id} was not added or loaded in this unit of work")

        wanted = {member_id: (position, done) for member_id, position, done in _turns_of(round_)}
        # Delete the turns that are gone first, because a new turn may take the
        # position one of them held, and (round_id, position) is unique.
        for turn in [turn for turn in record.turns if turn.member_id not in wanted]:
            record.turns.remove(turn)
        await self._session.flush()

        kept = {turn.member_id: turn for turn in record.turns}
        for member_id, (position, done) in wanted.items():
            turn = kept.get(member_id)
            if turn is None:
                record.turns.append(TurnRecord(member_id=member_id, position=position, done=done))
            else:
                turn.position = position
                turn.done = done


class SqlAlchemyUnitOfWork(UnitOfWork):
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self._sessions = sessions
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> Self:
        # The transaction starts with the session's first statement.
        self._session = self._sessions()
        self.rounds = SqlAlchemyRoundRepository(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            await super().__aexit__(exc_type, exc, traceback)
        finally:
            await self._open_session().close()

    async def commit(self) -> None:
        await self._open_session().commit()

    async def rollback(self) -> None:
        await self._open_session().rollback()

    def _open_session(self) -> AsyncSession:
        if self._session is None:
            raise RuntimeError("Use the unit of work in an `async with` block")
        return self._session


def unit_of_work_factory(engine: AsyncEngine) -> UnitOfWorkFactory:
    """Return what a command calls to start each of its units of work."""
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    return lambda: SqlAlchemyUnitOfWork(sessions)


def _turns_of(round_: Round) -> list[tuple[int, int, bool]]:
    """(member_id, position, done) for each turn, numbered in the order they were picked."""
    turns = [(member_id, True) for member_id in round_.done_ids]
    if round_.current_id is not None:
        turns.append((round_.current_id, False))
    return [(member_id, position, done) for position, (member_id, done) in enumerate(turns, start=1)]


def _to_round(record: RoundRecord) -> Round:
    # The relationship orders the turns by position.
    return Round(
        round_id=record.round_id,
        guild_id=record.guild_id,
        voice_channel_id=record.voice_channel_id,
        current_id=next((turn.member_id for turn in record.turns if not turn.done), None),
        done_ids=[turn.member_id for turn in record.turns if turn.done],
    )
