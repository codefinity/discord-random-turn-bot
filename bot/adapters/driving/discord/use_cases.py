"""The use cases the Discord adapter calls, each typed by its driving port.

main.py builds the implementations and hands them to the client. Commands
change something; queries only read.
"""

from dataclasses import dataclass

from bot.core.ports.driving.commands.turns import (
    PickPersonUseCase,
    StartOverUseCase,
    StartRoundUseCase,
)
from bot.core.ports.driving.queries.turns import GetRoundUseCase


@dataclass(frozen=True)
class UseCases:
    # --- Commands ---
    start_round: StartRoundUseCase  # /turns
    pick_person: PickPersonUseCase  # the "Pick a Person" button
    start_over: StartOverUseCase  # the "Start over" button

    # --- Queries ---
    get_round: GetRoundUseCase  # what the panel shows
