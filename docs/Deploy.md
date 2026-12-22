# Deploy on Ubuntu 20.04.6 LTS

This guide runs the bot on an Ubuntu 20.04.6 LTS server as a systemd service. The service starts the bot when the server boots, and restarts it if it crashes.

## Before you start

You need:

- The bot set up in Discord, with its token. See [Configure](Configure.md), steps 1 and 2.
- An Ubuntu 20.04.6 LTS server that you can reach over SSH with a user that can run `sudo`.
- Outgoing internet access on the server. The bot connects out to Discord, so you don't need to open any incoming ports.

Ubuntu 20.04 comes with Python 3.8, but the bot needs Python 3.14. You will install Python 3.14 with uv, only for the bot's user. Don't install Python with `apt`, and don't change the system's Python.

Run only one copy of the bot with the same token. If the bot is running on your computer, stop it before you start it on the server.

## 1. Install the tools

Install curl and git:

```sh
sudo apt update
sudo apt install -y curl git
```

Install uv into `/usr/local/bin`, so that every user can run it:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sudo env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh
uv --version
```

## 2. Create a user for the bot

```sh
sudo adduser --system --group --home /opt/randomturn randomturn
```

The bot runs as the `randomturn` user, which can't log in. The user's home folder, `/opt/randomturn`, will hold the code, Python and the database.

## 3. Get the code

Open a shell as the bot's user. Run the rest of the commands in steps 3 to 6 in this shell:

```sh
sudo -u randomturn -H bash
cd ~
```

If the code is in a git repository that the server can reach, clone it:

```sh
git clone <repository-url> app
```

Otherwise, copy it from your computer:

1. On your computer, in the project folder, pack the code into an archive. Leave out your `.venv`, `.env` and database:

   ```sh
   tar --exclude=.git --exclude=.venv --exclude=.env --exclude="*.db*" --exclude=__pycache__ --exclude=.pytest_cache -czf ../randomturn.tar.gz .
   scp ../randomturn.tar.gz <you>@<server>:/tmp/
   ```

   These commands work in PowerShell on Windows 10 and later, as well as on macOS and Linux.

2. On the server, in the bot user's shell, unpack the archive:

   ```sh
   mkdir app
   tar -xzf /tmp/randomturn.tar.gz -C app
   ```

## 4. Install Python and the libraries

```sh
cd ~/app
uv python install
uv sync --frozen --no-dev
```

- `uv python install` reads `.python-version` and installs Python 3.14 under `/opt/randomturn`. It warns that `/opt/randomturn/.local/bin` is not on your PATH. You can ignore the warning, because the bot runs the Python in `.venv` directly.
- `uv sync` creates `.venv` and installs the exact library versions from `uv.lock`, without the test tools.

## 5. Create the .env file

```sh
cp .env.example .env
chmod 600 .env
nano .env
```

Fill in `DISCORD_TOKEN`, as described in [Configure](Configure.md#3-fill-in-the-env-file).

Also set `DATABASE_PATH=/opt/randomturn/bot.db`. This keeps the database outside the `app` folder, so it is safe when you replace the code.

## 6. Try the bot

```sh
.venv/bin/python main.py
```

When the bot logs `Connected as <bot name>`, join a voice channel in Discord, open its text chat and type `/turns`. The bot should post a panel, and **Pick a Person** should show you under **Picked**.

Press **Ctrl+C** to stop the bot, then type `exit` to leave the bot user's shell.

## 7. Run the bot as a service

Run this step as your own user, not in the bot user's shell: the bot's user can't use `sudo`. If you haven't left that shell yet, type `exit`. `whoami` should print your own username, not `randomturn`.

Create the service file:

```sh
sudo tee /etc/systemd/system/randomturn.service > /dev/null <<'EOF'
[Unit]
Description=Random turn Discord bot
Wants=network-online.target
After=network-online.target

[Service]
User=randomturn
Group=randomturn
WorkingDirectory=/opt/randomturn/app
ExecStart=/opt/randomturn/app/.venv/bin/python main.py
Restart=on-failure
RestartSec=10
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=full
ProtectHome=yes

[Install]
WantedBy=multi-user.target
EOF
```

Start the service, and set it to start at boot:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now randomturn
systemctl status randomturn
```

The status should say `active (running)`.

## Everyday tasks

### Read the logs

```sh
journalctl -u randomturn -f          # follow new lines; Ctrl+C to stop
journalctl -u randomturn -b          # everything since the server booted
```

### Restart or stop the bot

Restart the bot after you change `.env`:

```sh
sudo systemctl restart randomturn
sudo systemctl stop randomturn
```

While the bot is stopped, clicks on panels fail ("This interaction failed"). When it starts again, every panel works as before: the rounds are in the database.

### Update the bot

Open a shell as the bot's user, and get the new code:

```sh
sudo -u randomturn -H bash
cd ~/app
git pull
```

If you copied the code instead, unpack the new archive over the old files with `tar -xzf /tmp/randomturn.tar.gz -C ~/app`.

Then, still in the bot user's shell, install any new libraries, leave the shell and restart the service:

```sh
uv sync --frozen --no-dev
exit
sudo systemctl restart randomturn
```

### Back up the database

The database is in WAL mode, so while the bot runs, recent changes may be in `bot.db-wal` beside it, and copying `bot.db` alone could miss them. `sqlite3` copies the database safely while the bot is running:

```sh
sudo apt install -y sqlite3
sudo -u randomturn sqlite3 /opt/randomturn/bot.db ".backup '/opt/randomturn/bot-backup.db'"
```

Copy `bot-backup.db` somewhere off the server.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `systemctl status` shows the service restarting again and again | The bot stops at start-up when a setting is wrong. Find the reason with `journalctl -u randomturn -n 50`, then see [Check the settings](Configure.md#4-check-the-settings). |
| `systemctl status` shows `status=200/CHDIR` | The service can't enter its `WorkingDirectory`, so the bot never starts. The code must be in `/opt/randomturn/app`, as in step 3: the service file's `ProtectHome=yes` hides `/home` from the service, so code under `/home` can't run. Move the code there, repeat step 4 as the bot's user, and use the service file from step 7 unchanged. |
| `systemctl status` shows `status=203/EXEC` | The service can't run `.venv/bin/python`. Usually `uv python install` and `uv sync` were run as another user, so `.venv` points to a Python that the bot's user can't reach. Delete `.venv` and repeat step 4 in the bot user's shell. |
| `/turns` doesn't appear in Discord | The invite link lacked the `applications.commands` scope, or Discord hasn't caught up. See [Check the settings](Configure.md#4-check-the-settings). |
| Members are told `This panel no longer works` | The panel's round is not in the database, usually because the database file was deleted or `DATABASE_PATH` changed. Post a new panel with `/turns`. |
| Every click is answered twice, or picks two people | Another copy of the bot is running with the same token, perhaps on your computer. Stop it. |
| `sudo` asks for the password for `randomturn` | You are still in the bot user's shell, and that user has no password and can't use `sudo`. Press Ctrl+C, type `exit`, and run the command again as your own user. |
| `uv: command not found` | uv isn't in `/usr/local/bin`. Repeat step 1. |
