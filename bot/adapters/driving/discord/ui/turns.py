"""Discord UI for handing out turns: the /turns command, and the panel it posts.

The panel shows whose turn it is ("Picked") and who has had a turn ("Done"),
with a "Pick a Person" and a "Start over" button. Each button's custom ID
carries the round's ID, so the buttons keep working after a restart: the
client registers them as dynamic items in setup_hook.
"""

from collections.abc import Callable, Sequence
from re import Match
from typing import Any, Self, cast

import discord
from discord import app_commands

from bot.adapters.driving.discord.ui.messages import client_of, refuse, report_failure
from bot.adapters.driving.discord.use_cases import UseCases
from bot.core.domain.errors import DomainError
from bot.core.ports.driving.commands.turns import (
    PickPersonUseCase,
    RoundActionRequest,
    StartOverUseCase,
    StartRoundRequest,
)
from bot.core.ports.driving.queries.turns import GetRoundRequest, RoundView

# Discord allows at most 1024 characters in an embed field's value.
FIELD_VALUE_LIMIT = 1024


@app_commands.command(
    name="turns",
    description="Post a panel that picks the people in a voice channel one at a time, at random.",
)
@app_commands.guild_only()
async def turns_command(interaction: discord.Interaction) -> None:
    use_cases = client_of(interaction).use_cases
    # Discord makes every interaction's ID unique, so it serves as the round's.
    round_id = interaction.id
    request = StartRoundRequest(
        round_id=round_id,
        guild_id=cast(int, interaction.guild_id),
        channel_id=cast(int, interaction.channel_id),
        actor_id=interaction.user.id,
    )
    # No defer(): a refusal must be private and the panel public, and the
    # first reply decides which. Both use cases only touch the local database.
    try:
        await use_cases.start_round.execute(request)
        round_view = await use_cases.get_round.execute(GetRoundRequest(round_id))
    except DomainError as error:
        await refuse(interaction, error)
        return
    await interaction.response.send_message(embed=panel_embed(round_view), view=panel_buttons(round_id))


def panel_buttons(round_id: int) -> discord.ui.View:
    """The panel's buttons, for sending once."""
    view = discord.ui.View(timeout=None)
    view.add_item(PickPersonButton(round_id))
    view.add_item(StartOverButton(round_id))
    # Stopped before it is sent, so discord.py does not keep it: it would then
    # handle each click as well as the dynamic items registered in setup_hook,
    # and pick twice.
    view.stop()
    return view


def panel_embed(round_view: RoundView) -> discord.Embed:
    """Draw the panel: whose turn it is, and who is done.

    Members are shown as mentions, which Discord displays as their names
    without notifying them, because mentions in embeds never ping.
    """
    embed = discord.Embed(
        title="\N{GAME DIE} Pick a Person",
        description=f"Picks someone in <#{round_view.voice_channel_id}> who hasn't had a turn yet.",
        colour=discord.Colour.blurple(),
    )
    embed.add_field(name="\N{DIRECT HIT} Picked", value=_picked(round_view), inline=False)
    embed.add_field(
        name=f"\N{WHITE HEAVY CHECK MARK} Done ({len(round_view.done_ids)})",
        value=_done(round_view.done_ids),
        inline=False,
    )
    return embed


def _picked(round_view: RoundView) -> str:
    if round_view.current_id is not None:
        return f"<@{round_view.current_id}>"
    if round_view.everyone_done:
        return (
            f"Nobody left to pick: everyone in <#{round_view.voice_channel_id}> has had a turn. "
            "Press **Start over** to go again."
        )
    return "Nobody yet. Press **Pick a Person**."


def _done(done_ids: Sequence[int]) -> str:
    """Number the members in the order they were picked, keeping the latest if they don't all fit."""
    if not done_ids:
        return "Nobody yet."
    lines = [f"{number}. <@{member_id}>" for number, member_id in enumerate(done_ids, start=1)]
    # Leave out the earliest, one at a time, until the rest fit. One line
    # always fits, so this ends.
    left_out = 0
    while True:
        note = f"…and {left_out} earlier\n" if left_out else ""
        value = note + "\n".join(lines[left_out:])
        if len(value) <= FIELD_VALUE_LIMIT:
            return value
        left_out += 1


# --- Buttons --------------------------------------------------------------------


type RoundUseCase = PickPersonUseCase | StartOverUseCase


class PickPersonButton(
    discord.ui.DynamicItem[discord.ui.Button[discord.ui.View]],
    template=r"randomturn:pick:(?P<round_id>[0-9]+)",
):
    def __init__(self, round_id: int) -> None:
        super().__init__(
            discord.ui.Button(
                label="Pick a Person",
                emoji="\N{GAME DIE}",
                style=discord.ButtonStyle.primary,
                custom_id=f"randomturn:pick:{round_id}",
            )
        )
        self.round_id = round_id

    @classmethod
    async def from_custom_id(
        cls, interaction: discord.Interaction, item: discord.ui.Item[Any], match: Match[str], /
    ) -> Self:
        return cls(int(match["round_id"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        await _act_on_round(interaction, self.round_id, lambda use_cases: use_cases.pick_person)


class StartOverButton(
    discord.ui.DynamicItem[discord.ui.Button[discord.ui.View]],
    template=r"randomturn:startover:(?P<round_id>[0-9]+)",
):
    def __init__(self, round_id: int) -> None:
        super().__init__(
            discord.ui.Button(
                label="Start over",
                emoji="\N{ANTICLOCKWISE DOWNWARDS AND UPWARDS OPEN CIRCLE ARROWS}",
                style=discord.ButtonStyle.secondary,
                custom_id=f"randomturn:startover:{round_id}",
            )
        )
        self.round_id = round_id

    @classmethod
    async def from_custom_id(
        cls, interaction: discord.Interaction, item: discord.ui.Item[Any], match: Match[str], /
    ) -> Self:
        return cls(int(match["round_id"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        await _act_on_round(interaction, self.round_id, lambda use_cases: use_cases.start_over)


async def _act_on_round(
    interaction: discord.Interaction,
    round_id: int,
    use_case: Callable[[UseCases], RoundUseCase],
) -> None:
    """Run a button's command, then redraw the panel from the query."""
    # discord.py only logs errors raised by a dynamic item, so the member would
    # see nothing; report them here instead.
    try:
        # Acknowledge the click straight away, without a reply: the panel
        # itself changes. Another click on the panel may hold the database for
        # a moment, and Discord allows only 3 seconds for the first answer.
        await interaction.response.defer()
        use_cases = client_of(interaction).use_cases
        request = RoundActionRequest(round_id=round_id, actor_id=interaction.user.id)
        try:
            await use_case(use_cases).execute(request)
            round_view = await use_cases.get_round.execute(GetRoundRequest(round_id))
        except DomainError as error:
            await refuse(interaction, error)
            return
        await interaction.edit_original_response(embed=panel_embed(round_view))
    except Exception as error:
        await report_failure(interaction, error)
