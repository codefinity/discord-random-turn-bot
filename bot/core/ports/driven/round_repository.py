"""Port for loading and storing rounds on the write side (the commands).

A repository belongs to one unit of work: what it adds or saves is kept only
when that unit of work commits.
"""

from abc import ABC, abstractmethod

from bot.core.domain.round import Round


class RoundRepository(ABC):
    @abstractmethod
    async def add(self, round_: Round) -> None:
        """Store a new round."""

    @abstractmethod
    async def get(self, round_id: int) -> Round | None:
        """Return the round, or None if there is no such round.

        Nobody else can change the round until this unit of work ends, so two
        clicks on the same panel cannot both pick from the same state.
        """

    @abstractmethod
    async def save(self, round_: Round) -> None:
        """Store the changes made to a round that this repository's get() returned, or that was passed to add()."""
