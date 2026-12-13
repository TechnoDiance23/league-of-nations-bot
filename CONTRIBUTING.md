# Contributing

Thank you for helping. Please read the [Code of Conduct](CODE_OF_CONDUCT.md) first.

## Set-up

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Before opening a pull request

```bash
ruff check .
pytest
pip-audit -r requirements.txt
```

- Keep changes focused; one topic per pull request.
- Add or update tests for behaviour changes. Tests must not need a Discord token or network access; use the fakes in `tests/conftest.py`.
- Never commit tokens, `.env`, `config/bot.json`, `data/` or `backups/`, or real server/channel IDs. Use placeholders such as `111111111111111111` in examples.
- New user-facing messages go through `utils/i18n.t()` with entries in both `locales/en.json` and `locales/tr.json`.
- New or renamed slash commands need English strings in `locales/commands.en.json` (the tests enforce this) and a regenerated `docs/commands.md` (`python scripts/generate_command_reference.py`).
- Privileged commands need a run-time permission check, not only `default_permissions`.
- Code comments and docstrings are in English.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`, `ci:`.

## Releases

Versions follow [SemVer](https://semver.org/). Update `CHANGELOG.md` and the version in `pyproject.toml`, then push a tag `vX.Y.Z`; the release workflow creates the GitHub Release from the changelog section.

## Licence

By contributing you agree that your contributions are licensed under the MIT License of this project.
