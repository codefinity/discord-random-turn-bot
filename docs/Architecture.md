# Architecture to be followed

This bot follows the architecture of `discord-create-new-channel-bot` (hexagonal, with commands kept apart from queries), with one change requested by the user: the commands and the queries reach the database differently. Commands use SQLAlchemy's ORM; queries use plain SQL.

## Hexagonal Architecture

The core holds the business logic and defines ports (interfaces) for everything it needs from outside. Adapters connect the core to the outside world:

```
Discord -> Driving adapters -> Core -> Driven adapters -> Discord, database, randomness
```

The core never imports `discord`, `sqlalchemy`, `aiosqlite` or `sqlite3`.

## Driving Adapters

All input comes from Discord, through discord.py. There is no REST API, because nothing outside Discord calls the bot.

Discord adapter (`adapters/driving/discord/`), which calls the core only through driving ports:
- The client (`client.py`): registers the `/turns` command and the panel's buttons when it starts.
- UI (`ui/`): `turns.py` holds the `/turns` command, the panel's embed and its two buttons; `messages.py` the replies, including `explain()`, which turns every `DomainError` into words.

The panel's buttons are discord.py *dynamic items*: each button's custom ID carries its round's ID (`randomturn:pick:<round_id>`, `randomturn:startover:<round_id>`), so a click finds its round even after a restart, without the bot remembering which message holds which panel.

## Core

- `domain/`: the `Round` entity, which holds the rule for who gets the next turn (`Round.next_turn`), and the `DomainError` types.
- `ports/`: the interfaces that the core defines.
  - `driving/`: what the core offers to driving adapters. One port per use case, with its request type, split into commands and queries.
    - `commands/turns.py`: `StartRound` (`/turns`), `PickPerson` and `StartOver` (the buttons).
    - `queries/turns.py`: `GetRound`, and the `RoundView` read model it returns.
  - `driven/`: what the core needs from outside.
    - `UnitOfWork` and `RoundRepository`: the write side. A unit of work is one transaction; its repository loads and stores `Round` entities.
    - `RoundReader`: the read side. It returns `RoundView` read models straight from storage.
    - `VoicePlatform`: who is in which voice channel, read from Discord.
    - `Randomizer`: chooses one of several options at random. It is the only port that is not async, because it does no I/O and the `Round` entity calls it in the middle of a rule.
- `use_cases/`: one folder per use case, split like the driving ports. `round_access.py` holds the checks the commands share: the round exists, its voice channel exists, and the member who clicked is in it.

## Commands and Queries (CQRS)

Use cases that change something (commands) are kept apart from use cases that only read (queries), down to how they reach the database.

```
            commands                                   queries
StartRound, PickPerson, StartOver                     GetRound
               |                                          |
     UnitOfWork + RoundRepository                    RoundReader
               |                                          |
   SQLAlchemy ORM (adapters/driven/sqlalchemy/)   plain SQL (adapters/driven/sqlite/)
               |                                          |
               +----------> one SQLite file <-------------+
                            (schema: dbscript.sql)
```

- **Write side.** A command opens a unit of work, loads the `Round` entity through the repository, lets the entity apply the rule, saves it and commits. The SQLAlchemy adapter maps the tables with ORM classes of its own (`records.py`), and copies between them and the core's `Round`, so the core knows nothing of SQLAlchemy. Commands return nothing.
- **Read side.** A query asks the `RoundReader`, which runs one hand-written SQL statement and builds the `RoundView` from the rows. It loads no entity and has a connection of its own, opened with `PRAGMA query_only`, so it cannot change anything.
- **One database, no events.** Both sides use the same tables, so there is no separate read database to keep in step, and no events or command bus. The `UseCases` container given to the Discord client plays the part of a bus.
- **The UI asks a query for what to show.** After a command, the button handler runs `GetRound` and redraws the panel from the `RoundView`. The UI does not compute what to show from Discord or from the command.

## Driven Adapters

- SQLAlchemy adapter (`adapters/driven/sqlalchemy/`), the write side: implements `UnitOfWork` and `RoundRepository` with SQLAlchemy's async ORM (`unit_of_work.py`), maps the tables (`records.py`) and connects to SQLite (`engine.py`).
- SQLite adapter (`adapters/driven/sqlite/`), the read side and the schema: owns `dbscript.sql` and creates the database (`schema.py`), and implements `RoundReader` with aiosqlite and plain SQL (`round_reader.py`).
- Discord adapter (`adapters/driven/discord/`): implements `VoicePlatform` from discord.py's cache. It is kept apart from the event handlers in `adapters/driving/discord/`, even though both use discord.py.
- Randomness adapter (`adapters/driven/randomness/`): implements `Randomizer` with `random.SystemRandom`.

To move to Postgres: point the SQLAlchemy engine at Postgres (the repository already asks for `SELECT ... FOR UPDATE`), and replace the SQLite adapter with a Postgres one that has the same schema and queries. The core does not change.

## Composition Root

`main.py` reads `.env`, creates the database, builds the adapters, passes them to the use cases and starts the bot. It is the only file that imports use case classes, and the only one that knows SQLite is in use.

## Data Ownership

Discord owns members' names and who is in which voice channel. The database stores only what Discord does not know:
- each round: its voice channel and server;
- each round's turns: who was picked, in what order, and whether their turn is over.

Members' names are not stored: the panel shows mentions, which Discord displays as names.

## Concurrency

discord.py handles clicks concurrently, and members in a voice channel may click **Pick a Person** at the same moment. If both clicks read the round before either saved it, both would pick from the same state. So each write transaction takes SQLite's write lock as it starts (`BEGIN IMMEDIATE`, in `engine.py`), and a second click waits until the first has committed, then reads what it saved. On Postgres the repository's `FOR UPDATE` would do the same. The read side is not blocked meanwhile: the database is in WAL mode, where readers read the last committed state while a write is in progress.

## Folder Layout

```
bot/
  core/
    domain/         # Round entity, errors
    ports/
      driving/
        commands/   # turns.py: StartRound, PickPerson, StartOver
        queries/    # turns.py: GetRound, RoundView
      driven/       # UnitOfWork, RoundRepository, RoundReader, VoicePlatform, Randomizer
    use_cases/      # round_access.py, shared by the commands
      commands/     # one folder per command
      queries/      # one folder per query
  adapters/
    driving/
      discord/      # the client, and the UseCases it is given
        ui/         # turns.py, messages.py
    driven/
      sqlalchemy/   # write side: UnitOfWork and RoundRepository, ORM records, engine
      sqlite/       # read side: RoundReader in plain SQL; dbscript.sql and schema.py
      discord/      # VoicePlatform implementation
      randomness/   # Randomizer implementation
main.py             # composition root
```

## Database

SQLite, in one file, in WAL mode. Postgres later, through the changes above.
