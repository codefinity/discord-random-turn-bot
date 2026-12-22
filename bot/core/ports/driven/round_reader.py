"""Port for reading rounds on the read side (the queries).

It returns read models straight from storage, without loading domain
entities, and never changes anything.
"""

from abc import ABC, abstractmethod

from bot.core.ports.driving.queries.turns import RoundView


class RoundReader(ABC):
    @abstractmethod
    async def get(self, round_id: int) -> RoundView | None:
        """Return the round as the panel shows it, or None if there is no such round."""
