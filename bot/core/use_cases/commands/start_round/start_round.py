"""/turns: start a round, for a new panel."""

from bot.core.domain.errors import NoVoiceChannel, NotInVoiceChannel
from bot.core.domain.round import Round
from bot.core.ports.driven.unit_of_work import UnitOfWorkFactory
from bot.core.ports.driven.voice_platform import VoicePlatform
from bot.core.ports.driving.commands.turns import StartRoundRequest, StartRoundUseCase


class StartRound(StartRoundUseCase):
    def __init__(self, *, platform: VoicePlatform, unit_of_work: UnitOfWorkFactory) -> None:
        self._platform = platform
        self._unit_of_work = unit_of_work

    async def execute(self, request: StartRoundRequest) -> None:
        round_ = Round(
            round_id=request.round_id,
            guild_id=request.guild_id,
            voice_channel_id=await self._voice_channel_for(request),
        )
        async with self._unit_of_work() as uow:
            await uow.rounds.add(round_)
            await uow.commit()

    async def _voice_channel_for(self, request: StartRoundRequest) -> int:
        """The voice channel the round picks from."""
        members = await self._platform.voice_members(request.channel_id)
        if members is None:
            # Used in a text channel: pick from the actor's voice channel.
            voice_channel_id = await self._platform.voice_channel_of(
                guild_id=request.guild_id, member_id=request.actor_id
            )
            if voice_channel_id is None:
                raise NoVoiceChannel
            return voice_channel_id

        # Used in a voice channel's text chat: pick from that voice channel.
        if all(member.member_id != request.actor_id for member in members):
            raise NotInVoiceChannel(request.channel_id)
        return request.channel_id
