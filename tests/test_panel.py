"""The panel /turns posts: what it shows, and its buttons."""

import asyncio

import pytest

from bot.adapters.driving.discord.ui.turns import (
    FIELD_VALUE_LIMIT,
    PickPersonButton,
    StartOverButton,
    panel_buttons,
    panel_embed,
)
from bot.core.ports.driving.queries.turns import RoundView
from tests.fakes import ALICE, BOB, CAROL, VOICE_ID

ROUND_ID = 1234567890123456789


def fields(view: RoundView) -> dict[str, str]:
    return {field.name: field.value for field in panel_embed(view).fields}


def test_a_new_panel_asks_for_the_first_pick():
    assert fields(RoundView(ROUND_ID, VOICE_ID, None, ())) == {
        "\N{DIRECT HIT} Picked": "Nobody yet. Press **Pick a Person**.",
        "\N{WHITE HEAVY CHECK MARK} Done (0)": "Nobody yet.",
    }


def test_the_panel_names_the_voice_channel_it_picks_from():
    assert f"<#{VOICE_ID}>" in panel_embed(RoundView(ROUND_ID, VOICE_ID, None, ())).description


def test_the_panel_shows_who_is_picked_and_who_is_done_in_order():
    assert fields(RoundView(ROUND_ID, VOICE_ID, CAROL, (BOB, ALICE))) == {
        "\N{DIRECT HIT} Picked": f"<@{CAROL}>",
        "\N{WHITE HEAVY CHECK MARK} Done (2)": f"1. <@{BOB}>\n2. <@{ALICE}>",
    }


def test_the_panel_says_when_nobody_is_left():
    picked = fields(RoundView(ROUND_ID, VOICE_ID, None, (ALICE, BOB)))["\N{DIRECT HIT} Picked"]
    assert picked.startswith("Nobody left to pick") and "Start over" in picked


def test_a_long_done_list_keeps_the_latest_and_counts_the_rest():
    done_ids = tuple(10**18 + n for n in range(60))  # 60 people with 19-digit IDs

    [done] = [value for name, value in fields(RoundView(ROUND_ID, VOICE_ID, None, done_ids)).items() if "Done" in name]

    assert len(done) <= FIELD_VALUE_LIMIT
    lines = done.splitlines()
    left_out = int(lines[0].removeprefix("…and ").removesuffix(" earlier"))
    assert lines[-1] == f"60. <@{done_ids[-1]}>"
    assert left_out + len(lines) - 1 == 60


def test_the_buttons_carry_the_round_id():
    async def build():
        return [item.custom_id for item in panel_buttons(ROUND_ID).children]

    assert asyncio.run(build()) == [f"randomturn:pick:{ROUND_ID}", f"randomturn:startover:{ROUND_ID}"]


def test_the_view_sent_is_already_stopped_so_each_click_is_handled_once():
    # discord.py would otherwise keep the view and handle each click twice:
    # once through it, once through the dynamic items registered at start-up.
    async def build():
        return panel_buttons(ROUND_ID).is_finished()

    assert asyncio.run(build())


@pytest.mark.parametrize("button", [PickPersonButton, StartOverButton])
def test_a_button_finds_its_round_from_its_custom_id_after_a_restart(button):
    custom_id = button(ROUND_ID).custom_id
    match = button.__discord_ui_compiled_template__.fullmatch(custom_id)

    rebuilt = asyncio.run(button.from_custom_id(None, None, match))

    assert rebuilt.round_id == ROUND_ID
