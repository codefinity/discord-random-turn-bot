"""Chooses with the operating system's randomness (driven adapter for the Randomizer port)."""

import random
from collections.abc import Sequence

from bot.core.ports.driven.randomizer import Randomizer


class SystemRandomizer(Randomizer):
    def __init__(self) -> None:
        # Seeded by the operating system rather than by the time the bot
        # started, so nobody can work out who will be picked next.
        self._random = random.SystemRandom()

    def choose(self, options: Sequence[int]) -> int:
        return self._random.choice(options)
