# Install

This guide installs the bot on your own computer and runs it there, to try it out or to work on it. To keep the bot running day and night on a server, follow [Deploy](Deploy.md) instead.

## What you need

- A computer running Windows, macOS or Linux, with an internet connection.
- The bot set up in Discord, as described in [Configure](Configure.md), steps 1 and 2.
- [uv](https://docs.astral.sh/uv/), which installs Python 3.14 and the bot's libraries. You don't need to install Python yourself.

## 1. Install uv

On Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

On macOS or Linux:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Open a new terminal, then check that uv works:

```sh
uv --version
```

## 2. Get the code

Clone the repository, or copy the project folder to your computer, and open a terminal in that folder:

```sh
git clone <repository-url> discord-random-turn-bot
cd discord-random-turn-bot
```

## 3. Install Python and the libraries

```sh
uv sync
```

This command:

- downloads Python 3.14 if your computer doesn't have it;
- creates a `.venv` folder in the project;
- installs discord.py, SQLAlchemy, aiosqlite, python-dotenv and pytest into that folder.

To install only what the bot needs to run, without pytest, use `uv sync --no-dev`.

## 4. Create the .env file

Copy `.env.example` to `.env`:

```sh
cp .env.example .env               # macOS or Linux
Copy-Item .env.example .env        # Windows PowerShell
```

Then fill in the values, as described in [Configure](Configure.md#3-fill-in-the-env-file).

## 5. Run the bot

```sh
uv run main.py
```

The bot logs its progress in the terminal. When it logs `Connected as <bot name>`, it is ready. To check that it works, join a voice channel in Discord, open its text chat, and type `/turns`. The bot should post a panel. Click **Pick a Person**: you should appear under **Picked**.

The bot creates its database, `bot.db`, in the project folder, unless `DATABASE_PATH` says otherwise.

To stop the bot, press **Ctrl+C**.

Run only one copy of the bot with the same token. Two copies would both answer every click. So stop the copy on your computer before you start one on a server.

### Run it from VS Code

You can also run the bot in VS Code's debugger, to stop at breakpoints:

1. Install the **Python** extension (it adds the Python Debugger).
2. Run `uv sync` once, so that the `.venv` folder exists.
3. Open **Run and Debug** (Ctrl+Shift+D), choose **Run bot**, and press **F5**.

The bot runs with the Python in `.venv`, in the project folder, so it reads the same `.env` file as `uv run main.py`. To stop it, press **Shift+F5**. **Run tests** runs pytest in the debugger the same way.

## Run the tests

```sh
uv run pytest
```

The tests don't connect to Discord and don't need a `.env` file. The database tests use a temporary SQLite file.

## Update the bot

Get the new code, then install any new libraries and start the bot again:

```sh
git pull
uv sync
uv run main.py
```
