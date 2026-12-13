# Operations: data, privacy, backup and recovery

## What the bot stores

All state is stored as JSON in `data/` (or `LON_DATA_DIR`). Nothing is sent to third parties except the optional translation endpoints you configure.

| Store | Personal data |
| --- | --- |
| `delegates.json` | Discord user IDs, in-game names, country, office, nickname, registration time, approval actor |
| `sticky_roles.json` | User IDs and their role IDs/names |
| `tickets.json` | Ticket owner/officer IDs and names, subject, outcome, resolution note. **Transcripts are not stored**; they are sent only by DM and to the ticket log channel. |
| `moderation.json` | Strike counts per user, case records with a **masked excerpt (up to 500 characters)** of the flagged message, chat-reset records |
| `applications.json` | Application answers submitted through the application modal |
| `active_votes.json`, `resolutions.json` | Voter user IDs and choices |
| `icj_cases.json`, `prosecution_inquiries.json`, `summits.json`, `embassies.json`, `ambassador_*.json` | Roleplay records with user IDs |
| `translation_channels.json`, `guild_settings.json` | Channel IDs and settings only |

Chat-reset transcripts are uploaded to the configured Discord log channel, not stored locally. Translation does not persist message text (an in-memory list of recent speakers' languages expires after 45 minutes).

`data/`, `backups/`, `.env` and `config/bot.json` are git-ignored. Never commit them.

### Retention and deletion

There is no automatic expiry. To remove a member's data, stop the bot, delete their entries (keyed by user ID) from the files above, and start the bot again. Consider deleting old backups as well.

## Backups

- On start-up and every `backup.interval_hours` (default 24) the bot writes `backups/lon-data-<UTC timestamp>.zip` and keeps the newest `backup.keep` (default 14).
- Manual: `python -m utils.backup create [--keep N]`, `python -m utils.backup list`.
- Copy backups off the host regularly; they contain the personal data listed above. Restrict permissions (`chmod 700 backups`).

## Restore

1. Stop the bot (a running bot would overwrite restored files).
2. `python -m utils.backup restore backups/lon-data-YYYYmmdd-HHMMSS.zip`
   The archive is validated first and the current data is snapshotted to a new archive before anything is replaced.
3. Start the bot.

## Corrupted data files

If a store cannot be parsed, the bot logs a `CRITICAL` message, moves the file to `<name>.json.corrupt-<timestamp>` and restores `<name>.json.bak` (the previous valid version). If no valid `.bak` exists the store starts empty and the corrupted file is kept for manual repair. Search the logs for `quarantined` after crashes or disk-full events.

## Upgrading

1. Stop the bot and run `python -m utils.backup create`.
2. Update the code and `pip install -r requirements.txt`.
3. Read `CHANGELOG.md` for configuration changes.
4. Start the bot; commands are re-synced automatically.

## Secrets

- Keep the bot token in `.env` (`chmod 600 .env`) or in your service manager's secret store.
- If a token is ever exposed, reset it immediately in the Developer Portal (Bot → Reset Token).
