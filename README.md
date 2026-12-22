# Random turn bot for Discord

This Discord bot picks people in a voice channel one at a time, at random, until everyone has had a turn. It is for stand-ups, games, and anything else where people take turns.

## How it works

1. A member types `/turns` in a voice channel's text chat. The bot posts a panel there that picks from the people in that voice channel. In a text channel, `/turns` picks from the voice channel the member is in.
2. Someone clicks **Pick a Person**. The bot picks someone in the voice channel at random, and shows them under **Picked**.
3. The next click moves that person to **Done**, and picks someone else who isn't done. Nobody is picked twice.
4. Once everyone in the voice channel has had a turn, the panel says so. **Start over** clears the panel, so that everyone can be picked again.

```
🎲 Pick a Person
Picks someone in 🔊 Stand-up who hasn't had a turn yet.

🎯 Picked
@Carol

✅ Done (2)
1. @Alice
2. @Bob

[ 🎲 Pick a Person ]  [ 🔄 Start over ]
```

## Rules

- Only the people in the panel's voice channel can click its buttons. Anyone else gets a reply that only they can see.
- Bots are never picked.
- Someone who joins the voice channel partway through can be picked. Someone in **Done** stays there, even if they leave and come back.
- Each panel keeps its own turns. Post a new panel with `/turns` at any time.
- The bot doesn't notify the person it picks: the panel shows them as a mention, which Discord displays as their name.

## What the bot stores

The bot keeps a small SQLite database. For each panel, it stores the voice channel and server it belongs to, and the user IDs of the people picked, in order. It doesn't store names or messages. **Start over** deletes that panel's picks. Panels are kept, so they still work after the bot restarts.

## Getting started

1. [Configure](docs/Configure.md): create the bot in Discord, invite it to your server and fill in the `.env` file.
2. [Install](docs/Install.md): install the bot on your own computer and run it there.
3. [Deploy](docs/Deploy.md): run the bot as a service on an Ubuntu 20.04.6 LTS server.

## Development

The project uses [uv](https://docs.astral.sh/uv/) and Python 3.14.

```sh
uv sync          # install Python 3.14 if needed, and the dependencies
uv run pytest    # run the tests (they don't connect to Discord)
uv run main.py   # run the bot (needs a .env file)
```

These documents describe the design:

- [Features](docs/Features.md): what the bot does, the defaults still to confirm, and the open questions.
- [Architecture](docs/Architecture.md): the hexagonal design, with commands on SQLAlchemy and queries in plain SQL.
- [Technology](docs/Technology.md): the libraries and tools used.
