"""Fake driven ports, for testing use cases without Discord or a database."""

import copy
from collections.abc import Sequence
from typing import Self

from bot.core.domain.round import Round
from bot.core.ports.driven.randomizer import Randomizer
from bot.core.ports.driven.round_reader import RoundReader
from bot.core.ports.driven.round_repository import RoundRepository
from bot.core.ports.driven.unit_of_work import UnitOfWork
from bot.core.ports.driven.voice_platform import VoiceMember, VoicePlatform
from bot.core.ports.driving.queries.turns import RoundView

GUILD_ID = 1
VOICE_ID = 10  # the voice channel the round picks from
OTHER_VOICE_ID = 11
TEXT_ID = 20  # a text channel
ROUND_ID = 900
ALICE = 100
BOB = 101
CAROL = 102
BOT_ID = 199


class FakePlatform(VoicePlatform):
    """Discord as a dictionary of who is in which voice channel."""

    def __init__(self) -> None:
        self.voice_channels: set[int] = {VOICE_ID, OTHER_VOICE_ID}
        self.voice: dict[int, int] = {}  # member ID -> voice channel ID
        self.bots: set[int] = set()

    def join(self, *member_ids: int, channel_id: int = VOICE_ID) -> None:
        for member_id in member_ids:
            self.voice[member_id] = channel_id

    async def voice_members(self, channel_id):
        if channel_id not in self.voice_channels:
            return None
        return tuple(
            VoiceMember(member_id=member_id, is_bot=member_id in self.bots)
            for member_id, in_channel in self.voice.items()
            if in_channel == channel_id
        )

    async def voice_channel_of(self, *, guild_id, member_id):
        return self.voice.get(member_id)


class FakeDatabase:
    """The rounds that units of work have committed."""

    def __init__(self) -> None:
        self.rounds: dict[int, Round] = {}
        self.commits = 0

    def unit_of_work(self) -> "FakeUnitOfWork":
        return FakeUnitOfWork(self)


class FakeRoundRepository(RoundRepository):
    """Keeps changes apart until its unit of work commits them, like a transaction."""

    def __init__(self, database: FakeDatabase) -> None:
        self._database = database
        self.pending: dict[int, Round] = {}

    async def add(self, round_):
        assert round_.round_id not in self._database.rounds, "rounds are added once"
        self.pending[round_.round_id] = copy.deepcopy(round_)

    async def get(self, round_id):
        round_ = self.pending.get(round_id) or self._database.rounds.get(round_id)
        return copy.deepcopy(round_)

    async def save(self, round_):
        self.pending[round_.round_id] = copy.deepcopy(round_)


class FakeUnitOfWork(UnitOfWork):
    def __init__(self, database: FakeDatabase) -> None:
        self._database = database

    async def __aenter__(self) -> Self:
        self.rounds = FakeRoundRepository(self._database)
        return self

    async def commit(self):
        self._database.rounds.update(self.rounds.pending)
        self.rounds.pending.clear()
        self._database.commits += 1

    async def rollback(self):
        self.rounds.pending.clear()


class FakeRoundReader(RoundReader):
    """Reads the fake database's committed rounds."""

    def __init__(self, database: FakeDatabase) -> None:
        self._database = database

    async def get(self, round_id):
        round_ = self._database.rounds.get(round_id)
        if round_ is None:
            return None
        return RoundView(
            round_id=round_.round_id,
            voice_channel_id=round_.voice_channel_id,
            current_id=round_.current_id,
            done_ids=tuple(round_.done_ids),
        )


class FakeRandomizer(Randomizer):
    """Chooses the first option, unless a test says whom to choose next."""

    def __init__(self) -> None:
        self.next: list[int] = []  # whom to choose, in turn, while they are options
        self.offered: list[list[int]] = []  # the options of each choice

    def choose(self, options: Sequence[int]) -> int:
        self.offered.append(list(options))
        if self.next and self.next[0] in options:
            return self.next.pop(0)
        return options[0]


def add_round(
    database: FakeDatabase,
    *,
    current_id: int | None = None,
    done_ids: Sequence[int] = (),
    voice_channel_id: int = VOICE_ID,
) -> Round:
    """Set up a committed round that picks from the voice channel."""
    round_ = Round(
        round_id=ROUND_ID,
        guild_id=GUILD_ID,
        voice_channel_id=voice_channel_id,
        current_id=current_id,
        done_ids=list(done_ids),
    )
    database.rounds[ROUND_ID] = round_
    return copy.deepcopy(round_)
