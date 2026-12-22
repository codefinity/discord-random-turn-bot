# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

This is a Discord bot, written in Python, that picks people in a voice channel one at a time, at random. Everything in `docs/Features.md` is built and tested, but the bot has not yet been run against a live Discord server. Read the specification in `docs/` before you design anything:

- `docs/Features.md`: the behaviour, the defaults chosen when building that the user has not confirmed yet, and the open questions.
- `docs/Architecture.md`: the hexagonal design with CQRS that you must follow. It follows `discord-create-new-channel-bot` (a sibling project), except that commands use SQLAlchemy and queries plain SQL, at the user's request.
- `docs/Technology.md`: the stack (Python, discord.py, SQLAlchemy, aiosqlite, SQLite, python-dotenv, pytest).
- User docs: `README.md`, `docs/Configure.md` (Discord setup, permissions, `.env`), `docs/Install.md` (run locally), `docs/Deploy.md` (systemd service on Ubuntu 20.04.6). Keep them in step when behaviour, settings or permissions change. The invite link in Configure.md encodes the permissions as the integer 19456 (View Channels, Send Messages, Embed Links) and needs the `applications.commands` scope.

## Commands

The project is managed with **uv**. Python 3.14 is pinned in `.python-version`, and `pyproject.toml` requires `>=3.14`.

```sh
uv sync                              # create .venv and install dependencies
uv run main.py                       # run the bot (needs a .env file; see .env.example)
uv run pytest                        # run all tests
uv run pytest tests/test_turns.py    # run one test file
uv run pytest -k "start_over"        # run tests whose names match
uv add <pkg>                         # add a runtime dependency
uv add --dev <pkg>                   # add a dev-only dependency
```

No linter or formatter is configured yet.

## Code layout

```
bot/core/domain/                  Round entity (next_turn, start_over), DomainError types
bot/core/ports/driving/commands/  turns.py: StartRound, PickPerson, StartOver and their requests
bot/core/ports/driving/queries/   turns.py: GetRound and its read model, RoundView
bot/core/ports/driven/            UnitOfWork + RoundRepository (write side), RoundReader (read side),
                                  VoicePlatform, Randomizer
bot/core/use_cases/commands/      one folder per command, implementing its port
bot/core/use_cases/queries/       one folder per query, implementing its port
bot/core/use_cases/round_access.py  require_round / require_present, shared by the commands
bot/adapters/driving/discord/     client.py (registers /turns and the buttons), use_cases.py (UseCases container)
bot/adapters/driving/discord/ui/  turns.py (/turns, panel embed, dynamic buttons), messages.py (replies;
                                  explain() maps every DomainError to text)
bot/adapters/driven/sqlalchemy/   write side: unit_of_work.py, records.py (ORM classes), engine.py
bot/adapters/driven/sqlite/       read side: round_reader.py (plain SQL); dbscript.sql and schema.py
bot/adapters/driven/discord/      voice_platform.py (VoicePlatform, from discord.py's cache)
bot/adapters/driven/randomness/   randomizer.py (Randomizer, random.SystemRandom)
main.py                           composition root: reads .env, creates the database, build_use_cases(), starts the client
tests/                            fakes.py + conftest.py (fake driven ports); test_round.py (domain), test_turns.py
                                  (commands), test_get_round.py (query), test_database.py (both database sides
                                  against a real file), test_panel.py (UI), test_settings.py, test_randomizer.py
```

A new use case is either a command or a query, and needs a driving port in `ports/driving/commands/` or `ports/driving/queries/`, an implementation in `use_cases/commands/<name>/` or `use_cases/queries/<name>/`, a field in `UseCases`, wiring in `main.build_use_cases`, and its `DomainError` types in `domain/errors.py` with a message in `ui/messages.explain`. Driving adapters import only driving ports, request types and read models, never use case classes; only `main.py` imports use case classes.

## Architecture

`docs/Architecture.md` has the full design. These are the rules that are easiest to break:

- **The core stays pure.** `bot/core/` must not import `discord`, `sqlalchemy`, `aiosqlite` or `sqlite3`. Test use cases with the fakes in `tests/fakes.py`.
- **Commands go through the write side, queries through the read side.** Commands open a unit of work (`async with self._unit_of_work() as uow`), load the `Round` entity with `uow.rounds.get`, let the entity apply the rule, `save` it and `commit`. They return nothing. Queries call `RoundReader`, which builds `RoundView` read models from plain SQL, and never load entities. Do not give the read side a way to write, or make a command read through `RoundReader`.
- **The write side uses SQLAlchemy's ORM; the read side does not.** `adapters/driven/sqlalchemy/` maps the tables with its own ORM classes (`records.py`) and copies between them and `Round` (`unit_of_work.py`); the core's `Round` is a plain dataclass and is not mapped. `adapters/driven/sqlite/round_reader.py` uses aiosqlite and hand-written SQL, on its own connection with `PRAGMA query_only = ON`.
- **`dbscript.sql` owns the schema.** SQLAlchemy does not create tables. When you change the schema, change `records.py` to match; `test_the_orm_records_match_dbscript` checks they agree.
- **One unit of work per request.** Use cases get a `UnitOfWorkFactory` and call it for each request: discord.py handles clicks concurrently, so they must not share one session.
- **Clicks on one panel run one after the other.** Every write transaction starts with `BEGIN IMMEDIATE` (`engine.py`), so a second click waits for the first to commit and then reads its result. Without it two simultaneous clicks fail with "database is locked" or pick from the same state; `test_two_clicks_at_once_are_handled_one_after_the_other` fails without it. The repository also asks for `FOR UPDATE`, which SQLite ignores and Postgres needs.
- **The repository keeps the records it loaded** (`SqlAlchemyRoundRepository._records`). The session's identity map holds them only weakly, so `save` would otherwise load them again.
- **The UI asks a query for what to show.** After a command, the button handler runs `GetRound` and redraws the panel from the `RoundView`.
- **Only people in the round's voice channel may use its panel.** The check lives in the use cases (`require_present`), not in the UI.
- **`main.py` is the composition root.** It is the only place that reads `.env` and chooses the adapters. The use cases need a `VoicePlatform` that needs the client, so `main.py` creates the client first and then sets `client.use_cases`.
- **Discord owns names and who is in voice.** Do not store display names; the panel shows mentions.

## Domain rules (from `docs/Features.md`)

- **Posting:** `/turns` (`StartRound`) picks from the voice channel whose text chat it was used in; anywhere else, from the voice channel the member is in. It refuses with `NoVoiceChannel` or `NotInVoiceChannel`. The round's ID is the `/turns` interaction's ID.
- **Picking:** `Round.next_turn` moves the current person to Done, then picks at random among the people present who are not done, offered to the `Randomizer` in ID order. `PickPerson` leaves out bots. When nobody is left, nobody is current, and `RoundView.everyone_done` is true.
- **Done** keeps the order people were picked in, and keeps people who left the voice channel.
- **Start over** (`StartOver`) clears the turns; the repository deletes their rows.
- **Defaults to confirm:** `docs/Features.md` lists the choices made without the user (the `/turns` trigger, who may click, bots, Start over) and the open questions. Ask the user instead of guessing.

## discord.py details that matter here

- The buttons are `DynamicItem`s (`PickPersonButton`, `StartOverButton`) whose custom IDs carry the round's ID, registered with `add_dynamic_items` in `setup_hook`, so panels posted before a restart still work.
- **`panel_buttons` stops the view before it is sent.** discord.py dispatches a click to the registered dynamic items *and* to a stored view holding the same custom ID, so a view left running would handle each click twice and pick two people. A view that is already finished is not stored. `View.stop()` only marks a view finished inside a running event loop, which is always the case in the bot; `test_the_view_sent_is_already_stopped_so_each_click_is_handled_once` checks it.
- discord.py only logs exceptions raised in a dynamic item's callback; `_act_on_round` catches them and calls `report_failure`, so the member gets an answer.
- Button handlers `defer()` first, then edit the panel with `edit_original_response`, or refuse with an ephemeral followup. `/turns` doesn't defer, because a refusal must be private and the panel public, and the first reply decides which.
- `setup_hook` syncs the command tree on every start. That is one request, and harmless.
- The client uses only the `guilds` and `voice_states` intents, neither of them privileged. discord.py caches every member who is in a voice channel, so `VoicePlatform` reads make no requests.
- Mentions in embeds never ping anyone.
- On Windows the console may use cp1252, so printing the panel's emoji from a script fails with `UnicodeEncodeError`; set `PYTHONIOENCODING=utf-8`.

## Database schema

The schema is in `bot/adapters/driven/sqlite/dbscript.sql`, and `schema.create_schema` runs it on every start-up and puts the database in WAL mode (so the read side can read during a write). It uses `IF NOT EXISTS` throughout, so running it again is harmless; changing a table or index there does not alter an existing database. It sticks to SQL that Postgres also accepts.

- `rounds`: one row per panel: `round_id` (the `/turns` interaction ID), `guild_id`, `voice_channel_id`, `started_at`. Rows are kept.
- `turns`: one row per person picked in a round: `member_id`, `position` (1 for the first picked), `done` (FALSE for the current turn), `picked_at`. The primary key `(round_id, member_id)` stops anyone being picked twice; `(round_id, position)` is unique; the partial unique index `ix_turns_current` allows one current turn per round. `started_at` and `picked_at` come from defaults and are not mapped in `records.py`.

## Configuration and deployment

- Settings come from `.env` (ignored by git): `DISCORD_TOKEN`, and optionally `DATABASE_PATH` (default `bot.db`). `main.parse_settings` reads them; `.env.example` documents them.
- The deployment target is **Ubuntu 20.04.6 LTS**. Its system Python is 3.8, so Python 3.14 is provisioned through uv (`uv python install`), not apt.
