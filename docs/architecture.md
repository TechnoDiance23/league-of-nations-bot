# Architecture

## Layout

```text
league-of-nations-bot/
├── main.py                  # Bot factory, intents, guild sync, allow-list, error handler, backups
├── cogs/
│   ├── core.py              # /help, /auto-setup, /bot-language
│   ├── delegation.py        # Registration, charter signing, offices, sticky roles, appointments
│   ├── voting.py            # General Assembly votes, elections, resolution archiving
│   ├── assembly.py          # Speakers' floor, caucus motions, points of order
│   ├── resolutions.py       # Resolution lookup
│   ├── embassies.py         # Missions, embassies, consulates, diplomatic notes
│   ├── ambassadors.py       # Ambassador appointment lifecycle
│   ├── treaties_icj.py      # Treaties, court, precedents, prosecution, gazette bulletins
│   ├── summits.py           # Peace/sanctions summits
│   ├── announcements.py     # Announcements and info channels
│   ├── tickets.py           # Private tickets, transcripts
│   ├── applications.py      # Staff/press applications
│   ├── chat_guard.py        # Channel media rules
│   ├── moderation.py        # Profanity strikes, timeouts, chat reset
│   ├── translation.py       # Chat translation pipeline
│   └── translation_languages.py
├── utils/
│   ├── config.py            # Configuration loading and per-guild settings
│   ├── branding.py          # Branding values from configuration
│   ├── i18n.py              # Message catalogues and command localisation
│   ├── storage.py           # Crash-safe JSON storage
│   ├── backup.py            # Backup/restore CLI
│   ├── constants.py         # Role specs, authority helpers, office classifier
│   ├── server_setup.py      # /auto-setup implementation
│   ├── un_gazette.py        # Country records, Official Gazette
│   ├── embed_factory.py     # Vote embeds and outcome rules
│   ├── charter_content.py   # Default charter text
│   ├── info_channels.py     # Rules/language channel texts
│   ├── profanity.py         # Profanity patterns
│   └── timeutil.py
├── locales/                 # en.json, tr.json, commands.en.json
├── config/bot.example.json
├── scripts/generate_command_reference.py
└── tests/
```

## Runtime model

- `main.create_bot()` builds a `commands.Bot`; `setup_hook` installs the command translator and loads every cog listed in `INITIAL_EXTENSIONS`. A failing cog is logged and recorded in `bot.failed_extensions` instead of stopping the bot.
- Slash commands are registered as global templates and copied to each guild on `on_ready`/`on_guild_join` (guild sync is instant). Stale global commands are cleared once per start.
- Buttons and selects are persistent views with stable `custom_id`s (for example `mc_vt_yes:<vote id>`); each cog re-registers views for open records in `cog_load`, so panels keep working after restarts.
- Background loops: vote expiry (`voting`), ambassador role reconciliation (`ambassadors`), automatic backups (`main`).

## Authority model

Authority comes from three sources, checked by helper functions in each cog:

1. Discord permissions (server owner, Administrator, and for some actions Manage Messages/Manage Channels).
2. Role names defined in `utils/constants.ROLE_SPECS` (optionally renamed via `roles.names`). Use `guilds.<id>.role_ids` to pin the exact role IDs; `effective_role_names()` then ignores look-alike roles.
3. The member's office code in `data/delegates.json` (for example `SG`, `UYD`, `Pres.`). Elevated offices requested at registration are queued for Secretariat approval and only become active when approved.

Slash commands that change server structure also set `default_permissions(administrator=True)`; the run-time checks still apply if a server admin changes command visibility.

## Storage

Each store is one JSON object file in `data/` managed by `utils.storage.StorageManager`:

- writes go to a temporary file, are fsync'ed and atomically replace the live file; the previous valid version is kept as `.bak`;
- an unreadable file is moved to `.corrupt-<timestamp>` and the `.bak` copy restored, so a corrupted file can never be silently replaced by an empty one;
- a re-entrant lock protects read-modify-write sequences (`update()` / `transaction()`); flows that await Discord between reading and writing re-check state (votes and tickets persist an "in progress" marker before awaiting);
- identifiers such as `ICJ-2026/004` come from `next_sequential_id()`, which uses the highest existing number.

Stores: `active_votes`, `resolutions`, `delegates`, `countries`, `charter_signatories`, `assembly`, `gazette`, `embassies`, `ambassador_appointments`, `ambassador_rooms`, `treaties`, `icj_cases`, `icj_precedents`, `prosecution_inquiries`, `tickets`, `sticky_roles`, `moderation`, `applications`, `summits`, `translation_channels`, `guild_settings`.

## Voting rules

`utils/embed_factory.compute_vote_outcome()`:

| Rule | Passes when |
| --- | --- |
| `majority` | yes > no |
| `two_thirds` | yes ≥ 2 × no |
| `unanimity` | no = 0 |

In every case abstentions are ignored, zero yes votes fail, and a tie fails. State votes (`cogs/voting.check_state_voter_eligibility`): observers and suspended states cannot vote; a registered Head of Delegation casts the state vote; otherwise the first authorised vote counts and `may_override_state_vote()` lets a Head of Delegation replace any vote and a Primary Representative replace an Alternate's vote. A voter may change their own vote until the vote closes.

## Localisation

See `utils/i18n.py`. Command base names are Turkish; `CommandTranslator` supplies English names, descriptions, option names and choices for every non-Turkish Discord locale from `locales/commands.en.json`. After adding or renaming a command, add its strings to that file (the test-suite fails on missing English localisations) and regenerate `docs/commands.md` with `python scripts/generate_command_reference.py`.

## Testing

`tests/` uses small fakes (`tests/conftest.py`) for members, guilds, channels and interactions; no Discord connection is made. `LON_DATA_DIR` points to a temporary directory and every test starts with empty stores.
