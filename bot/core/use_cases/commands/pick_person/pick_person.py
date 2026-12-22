""""Pick a Person": end the current turn and pick the next person at random."""

from bot.core.ports.driven.randomizer import Randomizer
from bot.core.ports.driven.unit_of_work import UnitOfWorkFactory
from bot.core.ports.driven.voice_platform import VoicePlatform
from bot.core.ports.driving.commands.turns import PickPersonUseCase, RoundActionRequest
from bot.core.use_cases.round_access import require_present, require_round


class PickPerson(PickPersonUseCase):
    def __init__(
        self,
        *,
        platform: VoicePlatform,
        unit_of_work: UnitOfWorkFactory,
        randomizer: Randomizer,
    ) -> None:
        self._platform = platform
        self._unit_of_work = unit_of_work
        self._randomizer = randomizer

    async def execute(self, request: RoundActionRequest) -> None:
        async with self._unit_of_work() as uow:
            round_ = await require_round(uow.rounds, request.round_id)
            members = await require_present(self._platform, round_.voice_channel_id, request.actor_id)
            # Bots (this one included) never get a turn.
            people = [member.member_id for member in members if not member.is_bot]
            round_.next_turn(people, self._randomizer.choose)
            await uow.rounds.save(round_)
            await uow.commit()
