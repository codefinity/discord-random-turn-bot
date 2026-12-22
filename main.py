"""Starts the bot.

This is the composition root: the only place that reads the configuration and
decides which adapters the core uses.
"""

import asyncio
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import discord
from dotenv import load_dotenv

from bot.adapters.driven.discord.voice_platform import DiscordVoicePlatform
from bot.adapters.driven.randomness.randomizer import SystemRandomizer
from bot.adapters.driven.sqlalchemy.engine import create_sqlite_engine
from bot.adapters.driven.sqlalchemy.unit_of_work import unit_of_work_factory
from bot.adapters.driven.sqlite.round_reader import SqliteRoundReader
from bot.adapters.driven.sqlite.schema import create_schema
from bot.adapters.driving.discord.client import RandomTurnClient
from bot.adapters.driving.discord.use_cases import UseCases
from bot.core.ports.driven.randomizer import Randomizer
from bot.core.ports.driven.round_reader import RoundReader
from bot.core.ports.driven.unit_of_work import UnitOfWorkFactory
from bot.core.ports.driven.voice_platform import VoicePlatform
from bot.core.use_cases.commands.pick_person import PickPerson
from bot.core.use_cases.commands.start_over import StartOver
from bot.core.use_cases.commands.start_round import StartRound
from bot.core.use_cases.queries.get_round import GetRound

DEFAULT_DATABASE_PATH = "bot.db"


@dataclass(frozen=True)
class Settings:
    token: str
    database_path: Path


def parse_settings(environment: Mapping[str, str]) -> Settings:
    """Read the settings from environment variables, or raise SystemExit with what to fix."""
    token = environment.get("DISCORD_TOKEN", "").strip()
    if not token:
        raise SystemExit("DISCORD_TOKEN is not set. Add the bot's token to the .env file.")
    database_path = environment.get("DATABASE_PATH", "").strip() or DEFAULT_DATABASE_PATH
    return Settings(token=token, database_path=Path(database_path))


def load_settings() -> Settings:
    """Read the settings from the environment, after loading them from .env."""
    load_dotenv()
    return parse_settings(os.environ)


def build_use_cases(
    *,
    platform: VoicePlatform,
    unit_of_work: UnitOfWorkFactory,
    reader: RoundReader,
    randomizer: Randomizer,
) -> UseCases:
    return UseCases(
        # Commands: the write side, through units of work.
        start_round=StartRound(platform=platform, unit_of_work=unit_of_work),
        pick_person=PickPerson(platform=platform, unit_of_work=unit_of_work, randomizer=randomizer),
        start_over=StartOver(platform=platform, unit_of_work=unit_of_work),
        # Queries: the read side.
        get_round=GetRound(reader=reader),
    )


async def run(settings: Settings) -> None:
    await create_schema(settings.database_path)
    # The write side (SQLAlchemy) and the read side (plain SQL) each have their
    # own connections to the same database file.
    engine = create_sqlite_engine(settings.database_path)
    try:
        reader = await SqliteRoundReader.open(settings.database_path)
        try:
            client = RandomTurnClient()
            client.use_cases = build_use_cases(
                platform=DiscordVoicePlatform(client),
                unit_of_work=unit_of_work_factory(engine),
                reader=reader,
                randomizer=SystemRandomizer(),
            )
            async with client:
                await client.start(settings.token)
        finally:
            await reader.close()
    finally:
        await engine.dispose()


def main() -> None:
    settings = load_settings()
    discord.utils.setup_logging()
    try:
        asyncio.run(run(settings))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
