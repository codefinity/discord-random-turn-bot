"""The database, against a real SQLite file: the write side (SQLAlchemy), the
read side (plain SQL), and the schema they share."""

import asyncio
import sqlite3
from contextlib import closing

import pytest

from bot.adapters.driven.sqlalchemy.engine import create_sqlite_engine
from bot.adapters.driven.sqlalchemy.records import Base
from bot.adapters.driven.sqlalchemy.unit_of_work import unit_of_work_factory
from bot.adapters.driven.sqlite.round_reader import SqliteRoundReader
from bot.adapters.driven.sqlite.schema import create_schema
from bot.core.domain.round import Round
from bot.core.ports.driving.commands.turns import RoundActionRequest
from bot.core.ports.driving.queries.turns import RoundView
from bot.core.use_cases.commands.pick_person import PickPerson
from tests.fakes import ALICE, BOB, CAROL, GUILD_ID, VOICE_ID, FakePlatform, FakeRandomizer

# A realistic 19-digit Discord ID, to check that IDs fit.
ROUND_ID = 1234567890123456789


def new_round(**turns) -> Round:
    return Round(round_id=ROUND_ID, guild_id=GUILD_ID, voice_channel_id=VOICE_ID, **turns)


def first(options):
    return options[0]


@pytest.fixture
def path(tmp_path):
    return tmp_path / "bot.db"


def with_database(path, scenario):
    """Run scenario(unit_of_work, reader) on a new database file, and return its result."""

    async def main():
        await create_schema(path)
        engine = create_sqlite_engine(path)
        reader = await SqliteRoundReader.open(path)
        try:
            return await scenario(unit_of_work_factory(engine), reader)
        finally:
            await reader.close()
            await engine.dispose()

    return asyncio.run(main())


async def add(unit_of_work, round_):
    async with unit_of_work() as uow:
        await uow.rounds.add(round_)
        await uow.commit()


async def get(unit_of_work, round_id=ROUND_ID):
    async with unit_of_work() as uow:
        return await uow.rounds.get(round_id)


async def change(unit_of_work, how):
    """Load the round, change it with how(round_), save it and commit."""
    async with unit_of_work() as uow:
        round_ = await uow.rounds.get(ROUND_ID)
        how(round_)
        await uow.rounds.save(round_)
        await uow.commit()


def turn_rows(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(
            "SELECT member_id, position, done FROM turns ORDER BY position"
        ).fetchall()


# --- Write side ---------------------------------------------------------------


def test_an_added_round_comes_back_with_its_turns(path):
    added = new_round(current_id=CAROL, done_ids=[BOB, ALICE])

    async def scenario(unit_of_work, reader):
        await add(unit_of_work, added)
        return await get(unit_of_work)

    assert with_database(path, scenario) == added
    assert turn_rows(path) == [(BOB, 1, 1), (ALICE, 2, 1), (CAROL, 3, 0)]


def test_each_pick_is_saved(path):
    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round())
        for _ in range(3):
            await change(unit_of_work, lambda round_: round_.next_turn([ALICE, BOB], first))
        return await get(unit_of_work)

    assert with_database(path, scenario) == new_round(current_id=None, done_ids=[ALICE, BOB])
    assert turn_rows(path) == [(ALICE, 1, 1), (BOB, 2, 1)]


def test_start_over_deletes_the_turns(path):
    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round(current_id=BOB, done_ids=[ALICE]))
        await change(unit_of_work, Round.start_over)
        return await get(unit_of_work)

    assert with_database(path, scenario) == new_round()
    assert turn_rows(path) == []


def test_a_new_turn_can_take_the_position_of_one_deleted_in_the_same_save(path):
    # Alice held position 1; after Start over, Bob takes it in the same save.
    def start_over_and_pick_bob(round_):
        round_.start_over()
        round_.next_turn([BOB], first)

    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round(current_id=BOB, done_ids=[ALICE]))
        await change(unit_of_work, start_over_and_pick_bob)
        return await get(unit_of_work)

    assert with_database(path, scenario) == new_round(current_id=BOB)
    assert turn_rows(path) == [(BOB, 1, 0)]


def test_changes_not_committed_are_thrown_away(path):
    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round())
        async with unit_of_work() as uow:
            round_ = await uow.rounds.get(ROUND_ID)
            round_.next_turn([ALICE], first)
            await uow.rounds.save(round_)
        with pytest.raises(RuntimeError):
            async with unit_of_work() as uow:
                await uow.rounds.add(Round(round_id=1, guild_id=GUILD_ID, voice_channel_id=VOICE_ID))
                raise RuntimeError  # say, Discord failed before the commit
        return await get(unit_of_work), await get(unit_of_work, round_id=1)

    assert with_database(path, scenario) == (new_round(), None)


def test_get_returns_none_for_an_unknown_round(path):
    async def scenario(unit_of_work, reader):
        return await get(unit_of_work)

    assert with_database(path, scenario) is None


def test_two_clicks_at_once_are_handled_one_after_the_other(path):
    # discord.py handles both clicks concurrently. If both read the round
    # before either saved it, both would pick Alice, and nobody would be done.
    platform = FakePlatform()
    platform.join(ALICE, BOB, CAROL)

    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round())
        pick = PickPerson(platform=platform, unit_of_work=unit_of_work, randomizer=FakeRandomizer())
        request = RoundActionRequest(round_id=ROUND_ID, actor_id=ALICE)
        await asyncio.gather(pick.execute(request), pick.execute(request))
        return await reader.get(ROUND_ID)

    view = with_database(path, scenario)

    assert (view.current_id, view.done_ids) == (BOB, (ALICE,))


# --- Read side ----------------------------------------------------------------


def test_the_read_side_reads_a_round_with_nobody_picked(path):
    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round())
        return await reader.get(ROUND_ID)

    assert with_database(path, scenario) == RoundView(
        round_id=ROUND_ID, voice_channel_id=VOICE_ID, current_id=None, done_ids=()
    )


def test_the_read_side_reads_what_the_write_side_saved(path):
    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round())
        for member_id in (CAROL, ALICE, BOB):
            await change(unit_of_work, lambda round_: round_.next_turn([member_id], first))
        return await reader.get(ROUND_ID)

    assert with_database(path, scenario) == RoundView(
        round_id=ROUND_ID, voice_channel_id=VOICE_ID, current_id=BOB, done_ids=(CAROL, ALICE)
    )


def test_the_read_side_returns_none_for_an_unknown_round(path):
    async def scenario(unit_of_work, reader):
        return await reader.get(ROUND_ID)

    assert with_database(path, scenario) is None


def test_the_read_side_cannot_write(path):
    async def scenario(unit_of_work, reader):
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            await reader._db.execute("INSERT INTO rounds (round_id, guild_id, voice_channel_id) VALUES (1, 1, 1)")
        return await reader.get(1)

    assert with_database(path, scenario) is None


def test_the_read_side_reads_during_a_write_without_seeing_it(path):
    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round())
        async with unit_of_work() as uow:
            round_ = await uow.rounds.get(ROUND_ID)  # takes the write lock
            round_.next_turn([ALICE], first)
            await uow.rounds.save(round_)
            await uow.rounds.get(ROUND_ID)  # flushes the change, still uncommitted
            during = await asyncio.wait_for(reader.get(ROUND_ID), timeout=2)
            await uow.commit()
        return during, await reader.get(ROUND_ID)

    during, after = with_database(path, scenario)

    assert (during.current_id, after.current_id) == (None, ALICE)


# --- Schema -------------------------------------------------------------------


def test_the_orm_records_match_dbscript(path):
    asyncio.run(create_schema(path))
    with closing(sqlite3.connect(path)) as db:
        for table in Base.metadata.sorted_tables:
            # (name, has a default) for each column in the database
            columns = {
                row[1]: row[4] is not None
                for row in db.execute(f"PRAGMA table_info({table.name})").fetchall()
            }
            mapped = {column.name for column in table.columns}
            assert mapped <= columns.keys(), table.name
            unmapped = columns.keys() - mapped
            assert all(columns[name] for name in unmapped), f"{table.name}: {unmapped} need a value"


def test_creating_the_schema_again_keeps_the_rows_and_uses_wal(path):
    async def scenario(unit_of_work, reader):
        await add(unit_of_work, new_round(current_id=ALICE))

    with_database(path, scenario)
    asyncio.run(create_schema(path))

    assert turn_rows(path) == [(ALICE, 1, 0)]
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode").fetchone() == ("wal",)
