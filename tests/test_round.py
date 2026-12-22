"""The Round entity: who gets the next turn."""

import pytest

from bot.core.domain.round import Round
from tests.fakes import ALICE, BOB, CAROL, GUILD_ID, ROUND_ID, VOICE_ID


def new_round(**turns) -> Round:
    return Round(round_id=ROUND_ID, guild_id=GUILD_ID, voice_channel_id=VOICE_ID, **turns)


def first(options):
    return options[0]


def test_the_first_pick_makes_it_someones_turn_with_nobody_done():
    round_ = new_round()

    assert round_.next_turn([ALICE, BOB], first) == ALICE
    assert (round_.current_id, round_.done_ids) == (ALICE, [])


def test_the_next_pick_moves_the_previous_person_to_done():
    round_ = new_round(current_id=ALICE)

    assert round_.next_turn([ALICE, BOB], first) == BOB
    assert (round_.current_id, round_.done_ids) == (BOB, [ALICE])


def test_nobody_done_is_offered_again():
    round_ = new_round(current_id=BOB, done_ids=[ALICE])
    offered = []

    round_.next_turn([ALICE, BOB, CAROL], lambda options: offered.append(options) or options[0])

    assert offered == [[CAROL]]


def test_done_lists_people_in_the_order_they_were_picked():
    round_ = new_round()
    for _ in range(3):
        round_.next_turn([CAROL, ALICE, BOB], lambda options: options[-1])
    round_.next_turn([CAROL, ALICE, BOB], first)

    assert round_.done_ids == [CAROL, BOB, ALICE]


def test_only_people_present_are_offered_in_id_order_once_each():
    round_ = new_round(done_ids=[ALICE])
    offered = []

    round_.next_turn([CAROL, BOB, CAROL], lambda options: offered.append(options) or options[0])

    assert offered == [[BOB, CAROL]]


def test_someone_done_stays_done_after_leaving():
    round_ = new_round(current_id=ALICE)

    round_.next_turn([BOB], first)  # Alice has left.

    assert (round_.current_id, round_.done_ids) == (BOB, [ALICE])


def test_when_everyone_has_had_a_turn_nobody_is_current():
    round_ = new_round(current_id=BOB, done_ids=[ALICE])

    assert round_.next_turn([ALICE, BOB], first) is None
    assert (round_.current_id, round_.done_ids) == (None, [ALICE, BOB])


def test_picking_again_when_nobody_is_left_changes_nothing():
    round_ = new_round(done_ids=[ALICE, BOB])

    assert round_.next_turn([ALICE, BOB], first) is None
    assert (round_.current_id, round_.done_ids) == (None, [ALICE, BOB])


def test_someone_who_joins_after_everyone_had_a_turn_can_be_picked():
    round_ = new_round(done_ids=[ALICE, BOB])

    assert round_.next_turn([ALICE, BOB, CAROL], first) == CAROL


def test_start_over_forgets_every_turn():
    round_ = new_round(current_id=CAROL, done_ids=[ALICE, BOB])

    round_.start_over()

    assert (round_.current_id, round_.done_ids) == (None, [])
    assert round_.next_turn([ALICE], first) == ALICE


def test_a_choice_that_is_not_waiting_is_refused():
    round_ = new_round(done_ids=[ALICE])

    with pytest.raises(ValueError):
        round_.next_turn([ALICE, BOB], lambda options: ALICE)
