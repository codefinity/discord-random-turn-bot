"""What a panel shows: whose turn it is, and who is done."""

from bot.core.domain.errors import UnknownRound
from bot.core.ports.driven.round_reader import RoundReader
from bot.core.ports.driving.queries.turns import GetRoundRequest, GetRoundUseCase, RoundView


class GetRound(GetRoundUseCase):
    def __init__(self, *, reader: RoundReader) -> None:
        self._reader = reader

    async def execute(self, request: GetRoundRequest) -> RoundView:
        view = await self._reader.get(request.round_id)
        if view is None:
            raise UnknownRound
        return view
