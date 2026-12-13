# Installation

## 1. Requirements

- Python 3.10, 3.11, 3.12 or 3.13
- A Discord application with a bot user ([Discord Developer Portal](https://discord.com/developers/applications))
- Optional: local translation services (see [translation.md](translation.md))

## 2. Install

```bash
git clone https://github.com/TechnoDiance23/league-of-nations-bot.git
cd league-of-nations-bot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# optional, for local language identification:
pip install -r requirements-translation.txt
```

## 3. Developer Portal settings

**Bot → Privileged Gateway Intents**

| Intent | Needed? | Why |
| --- | --- | --- |
| Message Content | **Yes** (default on in the bot) | Chat translation, chat guard (media rules) and profanity moderation read message text. Set `ENABLE_MESSAGE_CONTENT_INTENT=0` to run without it; those features then stop working. |
| Server Members | Optional | Better member lookups for rosters and sticky roles. Enable it in the portal *and* set `ENABLE_PRIVILEGED_INTENTS=1`. The bot verifies the portal setting at start-up and starts without it if it is off. |
| Presence | No | Not used. |

**Bot → Token:** reset and copy the token into `.env` as `DISCORD_TOKEN`. Never commit it.

## 4. Invite the bot (least privilege)

Use **OAuth2 → URL Generator** with the scopes `bot` and `applications.commands`, or this URL (replace `YOUR_CLIENT_ID`):

```
https://discord.com/oauth2/authorize?client_id=YOUR_CLIENT_ID&scope=bot+applications.commands&permissions=1375361822384
```

`1375361822384` grants exactly the permissions the bot uses instead of `Administrator`:

| Permission | Used for |
| --- | --- |
| View Channels, Send Messages, Send Messages in Threads, Embed Links, Attach Files, Read Message History | Panels, cards, transcripts |
| Manage Channels | `/auto-setup`, tickets, missions, summit rooms |
| Manage Roles | Creating/ordering roles, permission overwrites, role assignment |
| Manage Nicknames | Standardised delegate nicknames |
| Manage Webhooks | Translation messages posted under the author's name |
| Manage Messages | Chat reset, pinning panels, removing originals after translation |
| Moderate Members | Profanity timeouts |
| View Audit Log | Seeding the staff roster during setup |
| Manage Server | Updating the server description; the setup grants it to the staff role |
| Mention Everyone | Announcements that intentionally ping `@everyone` |
| Connect, Speak, Video, Mute Members, Deafen Members, Move Members | Voice room permission overwrites created by setup |

After inviting, move the bot's role **above** every role it must manage (Server Settings → Roles). Discord does not let a bot grant permissions it does not hold, so if you remove any of the above, `/auto-setup` may fail on the related channels.

## 5. Configure and run

```bash
cp .env.example .env                       # set DISCORD_TOKEN
cp config/bot.example.json config/bot.json # optional, see configuration.md
python main.py
```

On first start the bot creates `data/` (JSON storage) and `backups/` (zip snapshots). Slash commands are synced to each guild on start-up.

## 6. First-time server setup

A server administrator runs **`/auto-setup`** (`/otomatik-kurulum`). It creates or updates categories, roles, channels, voice rooms, permission overwrites and panels. Choose *keep* to leave existing empty channels untouched. Then set the bot language with **`/bot-language`** (`/bot-dili`).

## 7. Running as a service (example: systemd)

```ini
[Unit]
Description=League of Nations Bot
After=network-online.target

[Service]
WorkingDirectory=/opt/league-of-nations-bot
ExecStart=/opt/league-of-nations-bot/.venv/bin/python main.py
Restart=on-failure
User=lonbot
# Keep .env readable only by this user: chmod 600 .env

[Install]
WantedBy=multi-user.target
```
