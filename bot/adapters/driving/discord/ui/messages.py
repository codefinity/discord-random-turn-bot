"""Replies and error handling shared by the Discord UI."""

import logging
from typing import TYPE_CHECKING, cast

import discord

from bot.core.domain.errors import (
    DomainError,
    NoVoiceChannel,
    NotInVoiceChannel,
    UnknownRound,
    VoiceChannelGone,
)

if TYPE_CHECKING:
    from bot.adapters.driving.discord.client import RandomTurnClient

log = logging.getLogger(__name__)


def client_of(interaction: discord.Interaction) -> "RandomTurnClient":
    return cast("RandomTurnClient", interaction.client)


def explain(error: DomainError) -> str:
    """Tell the member, in plain words, why the bot refused."""
    match error:
        case NoVoiceChannel():
            return (
                "Join a voice channel first, or use `/turns` in a voice channel's chat. "
                "I pick from the people in that voice channel."
            )
        case NotInVoiceChannel(voice_channel_id=voice_channel_id):
            return f"Only the people in <#{voice_channel_id}> can use this. Join it first."
        case VoiceChannelGone():
            return (
                "The voice channel this panel picks from no longer exists. "
                "Use `/turns` to post a new panel."
            )
        case UnknownRound():
            return "This panel no longer works. Use `/turns` to post a new one."
        case _:
            return "I couldn't do that."


async def reply(interaction: discord.Interaction, message: str) -> None:
    """Send a reply only the member can see, whether or not the interaction was answered yet."""
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


async def refuse(interaction: discord.Interaction, error: DomainError) -> None:
    await reply(interaction, explain(error))


async def report_failure(interaction: discord.Interaction, error: BaseException) -> None:
    """Log an unexpected error and tell the member something went wrong."""
    log.error("Handling an interaction failed", exc_info=error)
    if isinstance(error, discord.Forbidden):
        message = (
            "I'm missing a permission I need for that. "
            "Ask a server admin to check my permissions."
        )
    else:
        message = "Something went wrong. Please try again."
    await reply(interaction, message)
