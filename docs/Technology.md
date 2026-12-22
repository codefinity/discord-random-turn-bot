# Technologies

## Language
Python 3.14 (pinned in .python-version)

## Package and environment manager
uv

## Libraries
- discord.py: the `/turns` command, the panel and its buttons, and who is in which voice channel
- SQLAlchemy (asyncio, ORM): the write side of the database (the commands)
- aiosqlite: async access to SQLite, for the read side in plain SQL (the queries), and as SQLAlchemy's driver
- python-dotenv: loads the settings from the .env file

## Testing
pytest

## UI
A Discord slash command (`/turns`), and an embed with buttons

## Database
SQLite. It can be replaced with Postgres later without changing the core (see Architecture.md).

## Configuration
A .env file holding the bot token, and optionally the path of the database file. `.env.example` lists the settings.

## Deployment
Ubuntu 20.04.6 LTS server. Its system Python is 3.8, so Python 3.14 is installed through uv (`uv python install`), not apt.
