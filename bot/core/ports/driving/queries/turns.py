"""Query ports for handing out turns: what the panel shows."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class GetRoundRequest:
    round_id: int


@dataclass(frozen=True)
class RoundView:
    """A round as the panel shows it."""

    round_id: int
    voice_channel_id: int
    current_id: int | None  # whose turn it is, if anyone's
    done_ids: tuple[int, ...]  # who has had a turn, in the order they were picked

    @property
    def everyone_done(self) -> bool:
        """Whether the last pick found nobody left: turns were handed out, and none is current."""
        return self.current_id is None and bool(self.done_ids)


class GetRoundUseCase(ABC):
    @abstractmethod
    async def execute(self, request: GetRoundRequest) -> RoundView:
        """Return the round, to draw its panel. Raises UnknownRound."""
