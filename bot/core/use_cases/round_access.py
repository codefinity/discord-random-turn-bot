"""Checks shared by the commands that act on a round."""

from bot.core.domain.errors import NotInVoiceChannel, UnknownRound, VoiceChannelGone
from bot.core.domain.round import Round
from bot.core.ports.driven.round_repository import RoundRepository
from bot.core.ports.driven.voice_platform import VoiceMember, VoicePlatform


async def require_round(rounds: RoundRepository, round_id: int) -> Round:
    """Return the round, or raise UnknownRound."""
    round_ = await rounds.get(round_id)
    if round_ is None:
        raise UnknownRound
    return round_


async def require_present(
    platform: VoicePlatform, voice_channel_id: int, actor_id: int
) -> tuple[VoiceMember, ...]:
    """Return who is in the voice channel, if the actor is one of them.

    Raises VoiceChannelGone if the channel no longer exists, or
    NotInVoiceChannel if the actor is not in it. Only the people in a round's
    voice channel may use its panel, so nobody else can skip their turns.
    """
    members = await platform.voice_members(voice_channel_id)
    if members is None:
        raise VoiceChannelGone
    if all(member.member_id != actor_id for member in members):
        raise NotInVoiceChannel(voice_channel_id)
    return members
