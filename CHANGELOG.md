# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-13

### Added
- Configuration layer (`config/bot.json`, documented `config/bot.example.json`) with per-guild settings for translation channels, locale and pinned role IDs; branding values (charter code, names, server description, presence, webhook name) are configurable.
- English/Turkish localisation: message catalogues in `locales/`, English command names, options and choices for every non-Turkish Discord client, `/bot-language` (`/bot-dili`) to set the server language. English is the default.
- Guild allow-list (`ALLOWED_GUILD_IDS` / `security.allowed_guild_ids`).
- Automatic data backups and `python -m utils.backup create|list|restore`.
- OpenAI-compatible `/chat/completions` support and configurable endpoints for chat translation (`TRANSLATION_LLM_URL`, `TRANSLATION_LLM_MODEL`, `TRANSLATION_LLM_API_KEY`, `LANGUAGE_ID_MODEL_PATH`); these were documented before but not implemented.
- Test-suite (pytest), ruff configuration, CI (lint, tests on Python 3.10–3.13, pip-audit, gitleaks), release workflow, Dependabot.
- Documentation: English README (Turkish moved to `README.tr.md`), installation with a least-privilege invite, configuration, command reference, architecture, translation, operations; LICENSE, THIRD_PARTY_NOTICES, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, issue and PR templates; brand assets in `docs/brand/`.

### Changed
- Server-specific channel/category IDs and community-specific texts removed from the source code (they remain in earlier git history; they are identifiers, not secrets).
- `fasttext-community` moved to the optional `requirements-translation.txt`; dependency ranges pinned.
- `main.py` can be imported without a token; the bot is created by `create_bot()`.
- The default `allowed_mentions` blocks `@everyone`/`@here` in bot messages unless a feature opts in (announcements).
- Primary Representatives can now replace an Alternate's state vote, as the charter describes.
- Diplomatic notes formerly labelled "encrypted" (Turkish "kriptolu") are now described as confidential: visible only to the target mission and not cryptographically encrypted. The `/send-note` (`/nota-gonder`) command, its options and the `secret` choice value are unchanged.
- `LICENSE` now contains only the MIT licence text; the note on what it covers moved to `THIRD_PARTY_NOTICES.md`.

### Fixed
- A corrupted data file was read as empty and the next write erased the whole store; corrupted files are now quarantined and the last good backup restored.
- `/otomatik-kurulum`: undefined `logger` (crash in error paths) and categories used before assignment (sidebar ordering never ran).
- Vote/election finalisation could run twice when the close button raced the expiry loop (duplicate resolutions or role grants).
- Resolution, treaty, court-case and charter-signature numbers were derived from the record count and could overwrite existing records.
- A decided court case could be ruled on again; a judge could rule on a case they filed.
- Tickets: closed tickets were still matched by channel; concurrent closes ran twice; ticket owners could "resolve" their own ticket with any outcome; the bot or owner could be removed from a ticket; transcripts silently stopped at 250 messages.
- `/sohbet-kayit-kanali` lacked a run-time admin check.
- Embed timestamps used naive UTC values that Discord treats as local time.
- README clone URL pointed to an old repository name.

## [0.1.0]

Initial public version (Turkish-first diplomatic roleplay bot).

[Unreleased]: https://github.com/TechnoDiance23/league-of-nations-bot/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/TechnoDiance23/league-of-nations-bot/releases/tag/v0.2.0
