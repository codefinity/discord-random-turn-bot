# Configure

This guide covers everything the bot needs before it can run. You create the bot in Discord, invite it to your server, and fill in the `.env` file. Then follow [Install](Install.md) to run the bot on your computer, or [Deploy](Deploy.md) to run it on a server.

## 1. Create the bot in Discord

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and sign in.
2. Click **New Application** and give it a name. Members will see this name on the bot. Click **Create**.
3. On the **General Information** page, copy the **Application ID**. You need it for the invite link in step 2.
4. On the **Bot** page, click **Reset Token** and copy the token. This is your `DISCORD_TOKEN`.
   - Discord shows the token only once. If you lose it, reset it again. The old token then stops working.
   - Anyone who has the token can control the bot, so keep it private. Never commit it to git; the project's `.gitignore` already excludes `.env`.
5. On the same page, leave the three **Privileged Gateway Intents** turned off. The bot doesn't need them.

## 2. Invite the bot to your server

You need the **Manage Server** permission on the server.

Open this link, with your Application ID in place of `APPLICATION_ID`:

```
https://discord.com/oauth2/authorize?client_id=APPLICATION_ID&scope=bot%20applications.commands&permissions=19456
```

Choose your server, leave every permission ticked, and click **Authorize**. To use the bot in several servers, open the link once for each.

The link has two scopes: `bot` adds the bot to the server, and `applications.commands` lets it add the `/turns` command. The number at the end grants exactly the permissions below. If you build the link yourself under **OAuth2 > URL Generator**, tick both scopes and these permissions:

| Permission | What the bot uses it for |
|---|---|
| View Channels | Seeing the voice channels, and who is in them |
| Send Messages | Posting the panel |
| Embed Links | Showing the panel as an embed |

Members need the **Use Application Commands** permission to use `/turns`, in the channels where they will use it. Discord gives it to everyone by default.

## 3. Fill in the .env file

The bot reads its settings from a file named `.env` in the folder it is started from. In the bot's folder, copy `.env.example` to `.env` and fill in the values:

| Setting | Required | What it is |
|---|---|---|
| `DISCORD_TOKEN` | Yes | The token from step 1. |
| `DATABASE_PATH` | No | Where the bot keeps its SQLite database file. The default is `bot.db` in the folder the bot is started from. The bot creates the file, but the folder must already exist. |

For example:

```sh
DISCORD_TOKEN=your-bot-token
DATABASE_PATH=/opt/randomturn/bot.db
```

- Keep `.env` private, because it holds the token. On Linux, run `chmod 600 .env`.
- If a setting is also set as an environment variable, the environment variable wins over `.env`.
- Restart the bot after you change `.env`.

## 4. Check the settings

When the bot starts, it checks the settings and stops if one is wrong:

| Message | What to do |
|---|---|
| `DISCORD_TOKEN is not set. Add the bot's token to the .env file.` | Add the token. Check that the file is named `.env` and is in the folder you start the bot from. |
| `Improper token has been passed.` | The token is wrong, or it was reset. Copy a new one from the **Bot** page. |

Once the bot is connected, it logs:

- `Registered the commands /turns`: Discord knows the command.
- `Connected as <bot name>, in <number> servers`: the bot is online.

`/turns` can take a minute to appear in Discord the first time. If it still doesn't show when you type `/`, reload Discord (Ctrl+R, or Cmd+R on macOS), and check that the invite link had the `applications.commands` scope.
