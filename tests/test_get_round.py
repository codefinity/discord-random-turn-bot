"""The query behind the panel (GetRound)."""

import asyncio
import copy

import pytest

from bot.core.domain.errors import UnknownRound
from bot.core.ports.driving.queries.turns import GetRoundRequest, RoundView
from bot.core.use_cases.queries.get_round import GetRound
from tests.fakes import ALICE, BOB, CAROL, ROUND_ID, VOICE_ID, add_round


def get_round(reader, round_id=ROUND_ID):
    return asyncio.run(GetRound(reader=reader).execute(GetRoundRequest(round_id)))


def test_returns_whose_turn_it_is_and_who_is_done(database, reader):
    add_round(database, current_id=CAROL, done_ids=[BOB, ALICE])

    assert get_round(reader) == RoundView(
        round_id=ROUND_ID, voice_channel_id=VOICE_ID, current_id=CAROL, done_ids=(BOB, ALICE)
    )


def test_refuses_an_unknown_round(reader):
    with pytest.raises(UnknownRound):
        get_round(reader)


@pytest.mark.parametrize(
    ("current_id", "done_ids", "everyone_done"),
    [(None, (), False), (ALICE, (), False), (BOB, (ALICE,), False), (None, (ALICE, BOB), True)],
)
def test_everyone_done_means_the_last_pick_found_nobody(current_id, done_ids, everyone_done):
    view = RoundView(ROUND_ID, VOICE_ID, current_id, done_ids)
    assert view.everyone_done is everyone_done


def test_the_query_changes_nothing(database, reader):
    add_round(database, current_id=CAROL, done_ids=[BOB])
    before = copy.deepcopy(database.__dict__)

    get_round(reader)

    assert database.__dict__ == before
