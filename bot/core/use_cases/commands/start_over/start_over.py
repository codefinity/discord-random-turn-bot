""""Start over": clear the round's turns, so that everyone can be picked again."""

from bot.core.ports.driven.unit_of_work import UnitOfWorkFactory
from bot.core.ports.driven.voice_platform import VoicePlatform
from bot.core.ports.driving.commands.turns import RoundActionRequest, StartOverUseCase
from bot.core.use_cases.round_access import require_present, require_round


class StartOver(StartOverUseCase):
    def __init__(self, *, platform: VoicePlatform, unit_of_work: UnitOfWorkFactory) -> None:
        self._platform = platform
        self._unit_of_work = unit_of_work

    async def execute(self, request: RoundActionRequest) -> None:
        async with self._unit_of_work() as uow:
            round_ = await require_round(uow.rounds, request.round_id)
            await require_present(self._platform, round_.voice_channel_id, request.actor_id)
            round_.start_over()
            await uow.rounds.save(round_)
            await uow.commit()
