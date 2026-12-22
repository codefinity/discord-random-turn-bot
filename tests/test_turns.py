"""The commands: /turns (StartRound), Pick a Person (PickPerson) and Start over (StartOver)."""

import asyncio

import pytest

from bot.adapters.driven.randomness.randomizer import SystemRandomizer
from bot.core.domain.errors import NoVoiceChannel, NotInVoiceChannel, UnknownRound, VoiceChannelGone
from bot.core.domain.round import Round
from bot.core.ports.driving.commands.turns import RoundActionRequest, StartRoundRequest
from bot.core.use_cases.commands.pick_person import PickPerson
from bot.core.use_cases.commands.start_over import StartOver
from bot.core.use_cases.commands.start_round import StartRound
from tests.fakes import (
    ALICE,
    BOB,
    BOT_ID,
    CAROL,
    GUILD_ID,
    OTHER_VOICE_ID,
    ROUND_ID,
    TEXT_ID,
    VOICE_ID,
    add_round,
)


def start_round(platform, database, *, channel_id=VOICE_ID, actor_id=ALICE):
    use_case = StartRound(platform=platform, unit_of_work=database.unit_of_work)
    request = StartRoundRequest(
        round_id=ROUND_ID, guild_id=GUILD_ID, channel_id=channel_id, actor_id=actor_id
    )
    asyncio.run(use_case.execute(request))


def pick(platform, database, randomizer, *, actor_id=ALICE):
    use_case = PickPerson(platform=platform, unit_of_work=database.unit_of_work, randomizer=randomizer)
    asyncio.run(use_case.execute(RoundActionRequest(round_id=ROUND_ID, actor_id=actor_id)))


def start_over(platform, database, *, actor_id=ALICE):
    use_case = StartOver(platform=platform, unit_of_work=database.unit_of_work)
    asyncio.run(use_case.execute(RoundActionRequest(round_id=ROUND_ID, actor_id=actor_id)))


def turns(database):
    round_ = database.rounds[ROUND_ID]
    return round_.current_id, round_.done_ids


# --- StartRound ---------------------------------------------------------------


def test_turns_in_a_voice_channels_chat_picks_from_that_voice_channel(platform, database):
    platform.join(ALICE)

    start_round(platform, database, channel_id=VOICE_ID)

    assert database.rounds == {
        ROUND_ID: Round(round_id=ROUND_ID, guild_id=GUILD_ID, voice_channel_id=VOICE_ID)
    }


def test_turns_in_a_text_channel_picks_from_the_members_voice_channel(platform, database):
    platform.join(ALICE, channel_id=OTHER_VOICE_ID)

    start_round(platform, database, channel_id=TEXT_ID)

    assert database.rounds[ROUND_ID].voice_channel_id == OTHER_VOICE_ID


def test_turns_in_a_text_channel_is_refused_to_a_member_not_in_voice(platform, database):
    with pytest.raises(NoVoiceChannel):
        start_round(platform, database, channel_id=TEXT_ID)
    assert database.rounds == {}


@pytest.mark.parametrize("elsewhere", [None, OTHER_VOICE_ID])
def test_turns_in_a_voice_channels_chat_is_refused_to_a_member_not_in_it(platform, database, elsewhere):
    if elsewhere is not None:
        platform.join(ALICE, channel_id=elsewhere)

    with pytest.raises(NotInVoiceChannel) as refusal:
        start_round(platform, database, channel_id=VOICE_ID)
    assert refusal.value.voice_channel_id == VOICE_ID
    assert database.rounds == {}


# --- PickPerson ---------------------------------------------------------------


def test_the_first_pick_shows_someone_with_nobody_done(platform, database, randomizer):
    add_round(database)
    platform.join(ALICE, BOB)
    randomizer.next = [BOB]

    pick(platform, database, randomizer)

    assert turns(database) == (BOB, [])


def test_the_next_pick_moves_the_previous_person_to_done(platform, database, randomizer):
    add_round(database, current_id=BOB)
    platform.join(ALICE, BOB, CAROL)

    pick(platform, database, randomizer)

    assert turns(database) == (ALICE, [BOB])


def test_nobody_is_picked_twice(platform, database):
    add_round(database)
    platform.join(ALICE, BOB, CAROL)
    randomizer = SystemRandomizer()

    for _ in range(3):
        pick(platform, database, randomizer)
    current, done = turns(database)

    assert sorted([*done, current]) == [ALICE, BOB, CAROL]


def test_once_everyone_has_had_a_turn_nobody_is_picked(platform, database, randomizer):
    add_round(database, current_id=CAROL, done_ids=[ALICE, BOB])
    platform.join(ALICE, BOB, CAROL)

    pick(platform, database, randomizer)

    assert turns(database) == (None, [ALICE, BOB, CAROL])


def test_bots_are_never_picked(platform, database, randomizer):
    add_round(database)
    platform.join(ALICE, BOT_ID)
    platform.bots.add(BOT_ID)

    pick(platform, database, randomizer)

    assert randomizer.offered == [[ALICE]]


def test_only_people_in_the_voice_channel_are_picked(platform, database, randomizer):
    add_round(database)
    platform.join(ALICE)
    platform.join(BOB, channel_id=OTHER_VOICE_ID)

    pick(platform, database, randomizer)

    assert randomizer.offered == [[ALICE]]


def test_pick_is_refused_to_someone_not_in_the_voice_channel(platform, database, randomizer):
    add_round(database, current_id=ALICE)
    platform.join(ALICE)
    platform.join(BOB, channel_id=OTHER_VOICE_ID)

    with pytest.raises(NotInVoiceChannel) as refusal:
        pick(platform, database, randomizer, actor_id=BOB)
    assert refusal.value.voice_channel_id == VOICE_ID
    assert (turns(database), database.commits) == ((ALICE, []), 0)


def test_pick_is_refused_when_the_voice_channel_is_gone(platform, database, randomizer):
    add_round(database, current_id=ALICE)
    platform.voice_channels.discard(VOICE_ID)

    with pytest.raises(VoiceChannelGone):
        pick(platform, database, randomizer)
    assert (turns(database), database.commits) == ((ALICE, []), 0)


def test_pick_is_refused_for_an_unknown_round(platform, database, randomizer):
    platform.join(ALICE)
    with pytest.raises(UnknownRound):
        pick(platform, database, randomizer)


# --- StartOver ----------------------------------------------------------------


def test_start_over_clears_picked_and_done(platform, database, randomizer):
    add_round(database, current_id=CAROL, done_ids=[ALICE, BOB])
    platform.join(ALICE, BOB, CAROL)

    start_over(platform, database)

    assert turns(database) == (None, [])
    pick(platform, database, randomizer)
    assert turns(database) == (ALICE, [])


def test_start_over_is_refused_to_someone_not_in_the_voice_channel(platform, database):
    add_round(database, current_id=ALICE)
    platform.join(ALICE)

    with pytest.raises(NotInVoiceChannel):
        start_over(platform, database, actor_id=BOB)
    assert turns(database) == (ALICE, [])


def test_start_over_is_refused_for_an_unknown_round(platform, database):
    platform.join(ALICE)
    with pytest.raises(UnknownRound):
        start_over(platform, database)
