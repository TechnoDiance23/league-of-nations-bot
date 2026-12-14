# Configuration

Configuration comes from three places (later wins):

1. Built-in defaults in `utils/config.py` — generic, no server IDs.
2. `config/bot.json` (path overridable with `LON_CONFIG`). Copy `config/bot.example.json`. The file is git-ignored because it usually contains server IDs.
3. Environment variables (`.env`) for secrets and service endpoints.

Keys starting with `_comment` are ignored, so the example file can document itself. An invalid JSON file stops the bot at start-up instead of silently using different settings.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DISCORD_TOKEN` | — (required) | Bot token |
| `COMMAND_PREFIX` | `!` | Prefix for the few text commands |
| `DEFAULT_LOCALE` | `en` | Default language when a server has none (`en`, `tr`) |
| `ALLOWED_GUILD_IDS` | empty | Comma-separated guild IDs; the bot leaves any other guild |
| `ENABLE_MESSAGE_CONTENT_INTENT` | `1` | Message Content intent |
| `ENABLE_PRIVILEGED_INTENTS` | `0` | Server Members intent (verified against the portal) |
| `LON_CONFIG` | `config/bot.json` | Configuration file |
| `LON_DATA_DIR` | `data/` | JSON storage directory |
| `LON_BACKUP_DIR` | `backups/` | Backup archive directory |
| `LON_DISABLE_BACKUPS` | `0` | Disable automatic backups |
| `LOG_LEVEL` | `INFO` | Python logging level |
| `TRANSLATION_API_URL` | `http://127.0.0.1:5000/translate` | LibreTranslate endpoint |
| `TRANSLATION_LLM_URL` | `http://127.0.0.1:8092/completion` | llama.cpp `/completion` or OpenAI-compatible `/chat/completions` |
| `TRANSLATION_LLM_MODEL` | empty | Model name for OpenAI-compatible endpoints |
| `TRANSLATION_LLM_API_KEY` | empty | API key (environment only; sent only over HTTPS or to loopback) |
| `LANGUAGE_ID_MODEL_PATH` | `/opt/league-translation/lid.176.ftz` | fastText language-ID model |

## `config/bot.json`

### `branding` (deployment-wide)

| Key | Meaning |
| --- | --- |
| `bot_name` | Display name used in texts |
| `organization_name.en` / `.tr` | Organisation name in help texts |
| `charter_code` | Charter identifier shown in panels and audit-log reasons (default `MC-KS-001`) |
| `community_name`, `community_website` | Optional reference to your game/community |
| `server_description` | Description set on Community servers by `/auto-setup` |
| `presence_text` | "Watching …" status |
| `translator_webhook_name` | Name of the translation webhook |

Branding is read at start-up; restart after changes.

### `locale`

`default` (`en`) and `supported` (`["en", "tr"]`). Server admins override the language per server with `/bot-language`.

### `roles.names` (deployment-wide)

Rename built-in roles by key, e.g. `{"secretary_general": "Secretary-General"}`. Keys are listed in `ROLE_KEYS` in `utils/constants.py`. The previous name becomes an alias, so `/auto-setup` renames the existing role instead of creating a duplicate.

### `governance`

`court.allow_party_judge` (default `false`): whether a judge may rule on a case they filed. Administrators are always allowed.

### `security`

`allowed_guild_ids`: restrict the bot to listed guilds (also `ALLOWED_GUILD_IDS`).

### `backup`

`on_startup` (true), `interval_hours` (24), `keep` (14). See [operations.md](operations.md).

### `translation`

Endpoint defaults (overridden by the environment variables above).

### `guild_defaults` and `guilds.<guild id>`

Per-guild settings. `guilds.<id>` is merged over `guild_defaults`.

| Key | Meaning |
| --- | --- |
| `locale` | Server language unless changed with `/bot-language` |
| `role_ids.<role key>` | Pin the role ID that grants authority. A different role with the same name then grants nothing (protection against look-alike roles). Legacy names of that role must also be the pinned role. |
| `translation.chat_category_id` | Text channels in this category are translated by default |
| `translation.category_default_languages` | Default languages for that category (`["en"]`) |
| `translation.bridge_language` | Language always included as a target (`en`) |
| `translation.channel_languages` | `{"<channel id>": "<language>"}` default room language |
| `translation.fixed_room_targets` | `{"<channel id>": {"<source>": [targets], "*": [targets]}}` exact targets per source language |

Runtime changes made with `/translation-enable` / `/translation-disable` are stored in `data/translation_channels.json` and take precedence over the file.

### Migrating from 0.1.x

Version 0.1.x hard-coded one server's translation channels. If you ran that version, its `data/translation_channels.json` still contains those channel languages and keeps working. To restore the chat category default and the fixed bilingual rooms, add a `guilds.<your guild id>.translation` block like the one in `config/bot.example.json`, using your own channel IDs.

## Multiple servers

Game data (delegates, countries, votes, treaties, cases) is stored per deployment, not per guild. Run one bot instance (with its own `LON_DATA_DIR`) per community and use `ALLOWED_GUILD_IDS` to keep each instance in its server. The bot logs a warning when it is in more than one guild.
