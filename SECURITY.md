# Security policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.2.x | Yes |
| < 0.2 | No |

## Reporting a vulnerability

Please **do not** open a public issue. Use GitHub's private vulnerability reporting on this repository (**Security → Report a vulnerability**). Include the affected version, steps to reproduce and the impact. You should receive an acknowledgement within 7 days.

## Scope and hardening notes

- **Tokens:** keep `DISCORD_TOKEN` and `TRANSLATION_LLM_API_KEY` in the environment or `.env` (never in `config/bot.json` or git). Reset a leaked bot token immediately in the Developer Portal.
- **Least privilege:** invite the bot with the permission set in [docs/installation.md](docs/installation.md) instead of Administrator.
- **Role spoofing:** authority is granted by role names. Pin role IDs with `guilds.<id>.role_ids` so a role created with the same name grants nothing, and keep Manage Roles restricted to trusted staff.
- **Guild restriction:** set `ALLOWED_GUILD_IDS` so the bot leaves servers it was not meant for.
- **Data:** `data/` and `backups/` contain user IDs and roleplay records; see [docs/operations.md](docs/operations.md).
- **Translation:** with a hosted LLM endpoint, chat messages are sent to that provider; the API key is only sent over HTTPS or to loopback addresses.
