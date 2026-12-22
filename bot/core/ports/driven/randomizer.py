"""Port for choosing at random, so tests can choose predictably.

This is the one port that is not async: choosing does no I/O, and the Round
entity calls it in the middle of a business rule (Round.next_turn).
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence


class Randomizer(ABC):
    @abstractmethod
    def choose(self, options: Sequence[int]) -> int:
        """Return one of the options, each as likely as the others. There is at least one."""
