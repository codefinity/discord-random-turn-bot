"""Port for one transaction on the write side (the commands).

A command opens a new unit of work for each request, with `async with`, and
calls commit() to keep its changes. Leaving the block without committing,
for example because of a refusal or an error, throws them away.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable
from types import TracebackType
from typing import Self

from bot.core.ports.driven.round_repository import RoundRepository


class UnitOfWork(ABC):
    # Set by __aenter__.
    rounds: RoundRepository

    @abstractmethod
    async def __aenter__(self) -> Self:
        """Start the transaction."""

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.rollback()

    @abstractmethod
    async def commit(self) -> None:
        """Keep every change made in this unit of work."""

    @abstractmethod
    async def rollback(self) -> None:
        """Throw away the changes not committed yet. Does nothing after commit()."""


# Each request needs a unit of work of its own: discord.py handles clicks
# concurrently, so they must not share one transaction.
type UnitOfWorkFactory = Callable[[], UnitOfWork]
