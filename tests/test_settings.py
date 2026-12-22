"""Reading the settings that come from .env."""

from pathlib import Path

import pytest

from main import parse_settings


def test_reads_the_token_and_database_path():
    settings = parse_settings({"DISCORD_TOKEN": " abc ", "DATABASE_PATH": "data/turns.db"})
    assert (settings.token, settings.database_path) == ("abc", Path("data/turns.db"))


@pytest.mark.parametrize("database_path", [None, "", "  "])
def test_the_database_path_defaults_to_bot_db(database_path):
    environment = {"DISCORD_TOKEN": "abc"}
    if database_path is not None:
        environment["DATABASE_PATH"] = database_path
    assert parse_settings(environment).database_path == Path("bot.db")


@pytest.mark.parametrize("environment", [{}, {"DISCORD_TOKEN": ""}, {"DISCORD_TOKEN": "  "}])
def test_stops_without_a_token(environment):
    with pytest.raises(SystemExit, match="DISCORD_TOKEN"):
        parse_settings(environment)
