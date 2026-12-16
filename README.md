<p align="center">
  <img src="docs/brand/logo-horizontal.svg" alt="League of Nations Bot" width="360">
</p>

# League of Nations Bot

A configurable Discord bot for diplomatic roleplay communities: accreditation and country registry, a General Assembly with equal state voting and elections, treaties, an international court and prosecution office, an Official Gazette, embassies and diplomatic notes, peace summits, chat translation, private tickets and moderation.

*[Türkçe README](README.tr.md)*

Developed by Mehmet Timur AKGÜL with AI-assisted tooling, including Claude (Anthropic) and OpenAI Codex.

> **Fictional roleplay only.** "League of Nations" refers to the historical inter-war organisation as a roleplay theme. The project is not affiliated with any real state, international organisation, or with Discord. It was originally built for the parlamentum.org roleplay community and is now configurable for any server.

## Why it is open

Turquastra projects are published in the open so that anyone can use, study, change and build on them, whether they are people doing the work by hand or AI agents working on their behalf. The aim is useful software and data that helps both people and AI systems do good work.

This bot was first written for one roleplay community and is now open so that any Discord community can run its own diplomatic simulation, translate it into new languages and adapt the rules to its needs. Issues, pull requests and forks are welcome under the MIT licence.

## Features

- **Accreditation and registry** — registration desk, charter signing, country status (founding, member, observer, suspended), country dossiers, sticky roles that survive leaving and rejoining.
- **General Assembly voting** — one state, one vote. A Head of Delegation casts the state vote; otherwise the first authorised delegate's vote counts, and a Primary Representative can replace an Alternate's vote. Simple majority, two-thirds and consensus rules; abstentions are excluded and a tie rejects. Adopted motions are archived as numbered resolutions.
- **Elections** — Assembly President, Council Chair, Court President and Head of Delegation, with automatic role assignment.
- **Treaties** — treaty cards with Sign, Ratify and Withdraw buttons restricted to heads of state and foreign ministers.
- **International court and prosecution** — case filing, summons, prosecutor briefs, verdicts archived with optional binding precedents; a judge cannot rule on a case they filed (configurable).
- **Official Gazette and announcements** — numbered gazette issues and announcement panels.
- **Missions and summits** — permanent missions, embassies, consulates, open or confidential notes (confidential: visible only to the target mission; not cryptographically encrypted), ambassador appointments, peace/sanctions summits with private text and voice rooms.
- **Chat translation** — optional, using local services (LibreTranslate, a llama.cpp server or an OpenAI-compatible endpoint).
- **Tickets** — private ticket channels with officer assignment, tracking numbers, DM results and UTF-8 transcripts sent to a log channel.
- **Moderation** — profanity guard with escalating timeouts, chat reset with archived transcripts.
- **Operations** — per-guild configuration, English/Turkish localisation, crash-safe JSON storage with automatic backups.

## Quick start

Requirements: Python 3.10–3.13 and a Discord application with a bot user.

```bash
git clone https://github.com/TechnoDiance23/league-of-nations-bot.git
cd league-of-nations-bot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then set DISCORD_TOKEN
python main.py
```

In Discord, a server administrator runs **`/auto-setup`** (`/otomatik-kurulum`) once. It creates the categories, roles, channels, permissions and panels.

Full instructions, including the Developer Portal settings and a least-privilege invite link: **[docs/installation.md](docs/installation.md)**.

## Documentation

| Topic | Document |
| --- | --- |
| Installation, intents and invite permissions | [docs/installation.md](docs/installation.md) |
| Configuration (`.env`, `config/bot.json`, per-guild settings) | [docs/configuration.md](docs/configuration.md) |
| Command reference | [docs/commands.md](docs/commands.md) |
| Architecture and data model | [docs/architecture.md](docs/architecture.md) |
| Chat translation services | [docs/translation.md](docs/translation.md) |
| Data, privacy, backup and recovery | [docs/operations.md](docs/operations.md) |
| Changelog | [CHANGELOG.md](CHANGELOG.md) |
| Contributing | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Security policy | [SECURITY.md](SECURITY.md) |

## Languages

English is the default. Turkish is fully supported:

- Slash command names, options and choices appear in English for every Discord client language except Turkish, which keeps the original Turkish names.
- Bot messages from the core commands follow the server language set with `/bot-language` (`/bot-dili`), or the user's Discord language when no server language is set.
- Many panel and roleplay texts are bilingual Turkish/English.

## Development

```bash
pip install -r requirements-dev.txt
ruff check .
pytest
pip-audit -r requirements.txt
```

The tests use lightweight Discord fakes and need no network access or bot token. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

The source code is released under the [MIT License](LICENSE), © 2026 Mehmet Timur AKGÜL. Third-party components and optional external models are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The project logo and social preview in `docs/brand/` are not covered by the MIT License; see [docs/brand/README.md](docs/brand/README.md).
