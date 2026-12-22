"""The Discord client: receives commands and clicks from Discord and hands them to the core (driving adapter)."""

import logging

import discord
from discord import app_commands

from bot.adapters.driving.discord.ui.messages import report_failure
from bot.adapters.driving.discord.ui.turns import PickPersonButton, StartOverButton, turns_command
from bot.adapters.driving.discord.use_cases import UseCases

log = logging.getLogger(__name__)


class RandomTurnClient(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.none()
        intents.guilds = True  # servers and their channels
        intents.voice_states = True  # who is in which voice channel
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.tree.error(self._on_command_error)
        self._use_cases: UseCases | None = None

    # The use cases need a VoicePlatform, which needs this client, so main.py
    # sets them after creating the client instead of passing them in.
    @property
    def use_cases(self) -> UseCases:
        if self._use_cases is None:
            raise RuntimeError("main.py must set use_cases before the bot starts")
        return self._use_cases

    @use_cases.setter
    def use_cases(self, use_cases: UseCases) -> None:
        self._use_cases = use_cases

    async def setup_hook(self) -> None:
        # Handle clicks on every panel's buttons, including panels posted
        # before a restart: each button's custom ID carries its round's ID.
        self.add_dynamic_items(PickPersonButton, StartOverButton)

        # Tell Discord about /turns. Sending the same commands again changes
        # nothing, so doing it at every start is harmless, and a new version's
        # commands appear without a separate step.
        self.tree.add_command(turns_command)
        commands = await self.tree.sync()
        log.info("Registered the commands %s", ", ".join(f"/{command.name}" for command in commands))

    async def on_ready(self) -> None:
        log.info("Connected as %s, in %d servers", self.user, len(self.guilds))

    async def _on_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        original = error.original if isinstance(error, app_commands.CommandInvokeError) else error
        await report_failure(interaction, original)
