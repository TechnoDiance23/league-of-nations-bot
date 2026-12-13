"""Extension loading and Discord application-command limits."""

import re

import discord
import pytest

import main
from utils.i18n import CommandTranslator

NAME_RE = re.compile(r"^[-_\wऀ-ॿ฀-๿]{1,32}$")


@pytest.fixture
async def bot():
    instance = main.create_bot(discord.Intents.default())
    # Initialise the client's event-loop state without logging in, so task
    # loops that wait for readiness simply wait until close() cancels them.
    await instance._async_setup_hook()
    await instance.setup_hook()
    yield instance
    await instance.close()


async def test_every_extension_loads(bot):
    assert bot.failed_extensions == {}
    assert set(main.INITIAL_EXTENSIONS) <= set(bot.extensions)


async def test_command_count_and_uniqueness(bot):
    commands = bot.tree.get_commands()
    names = [c.name for c in commands]
    assert len(names) == len(set(names))
    assert 0 < len(commands) <= 100  # Discord limit per scope (guild sync)


def _check_name(name):
    assert NAME_RE.match(name), name
    assert name == name.lower(), name


async def test_command_metadata_within_discord_limits(bot):
    for cmd in bot.tree.walk_commands():
        _check_name(cmd.name)
        assert 1 <= len(cmd.description) <= 100, (cmd.name, cmd.description)
        params = getattr(cmd, "parameters", [])
        assert len(params) <= 25, cmd.name
        seen_required_optional = False
        for p in params:
            _check_name(p.name)
            assert 1 <= len(p.description) <= 100, (cmd.name, p.name)
            assert len(p.choices) <= 25, (cmd.name, p.name)
            for choice in p.choices:
                assert 1 <= len(choice.name) <= 100, (cmd.name, choice.name)
            # Required options must precede optional ones.
            if not p.required:
                seen_required_optional = True
            else:
                assert not seen_required_optional, (cmd.name, p.name)


async def test_translated_payloads_are_valid(bot):
    translator = CommandTranslator()
    await bot.tree.set_translator(translator)
    localized_names: dict[str, set[str]] = {}
    missing = []
    for cmd in bot.tree.get_commands():
        payload = await cmd.get_translated_payload(bot.tree, translator)
        assert "tr" not in payload.get("name_localizations", {}), cmd.name
        en_name = payload["name_localizations"].get("en-US")
        if en_name is None:
            missing.append(cmd.name)
            continue
        _check_name(en_name)
        localized_names.setdefault("en-US", set())
        assert en_name not in localized_names["en-US"], f"duplicate localized name {en_name}"
        localized_names["en-US"].add(en_name)
        for loc_desc in payload["description_localizations"].values():
            assert 1 <= len(loc_desc) <= 100, (cmd.name, loc_desc)
        option_names = set()
        for opt in payload.get("options", []):
            loc = opt.get("name_localizations", {}).get("en-US", opt["name"])
            _check_name(loc)
            assert loc not in option_names, (cmd.name, loc)
            option_names.add(loc)
            for d in opt.get("description_localizations", {}).values():
                assert 1 <= len(d) <= 100, (cmd.name, opt["name"], d)
            for ch in opt.get("choices", []):
                for n in ch.get("name_localizations", {}).values():
                    assert 1 <= len(n) <= 100
        # Discord caps the combined text of one command at 4000 characters.
        total = len(cmd.name) + len(cmd.description) + sum(
            len(o["name"]) + len(o.get("description", "")) + sum(len(c["name"]) + len(str(c["value"])) for c in o.get("choices", []))
            for o in payload.get("options", [])
        )
        assert total <= 4000, cmd.name
    assert missing == [], f"commands without English localisation: {missing}"


async def test_privileged_setup_commands_default_to_administrators(bot):
    admin_only = {"otomatik-kurulum", "bot-dili", "oylama-paneli-kur", "duyuru-kanali", "resmi-gazete-kanali", "sohbet-kayit-kanali"}
    for cmd in bot.tree.get_commands():
        if cmd.name in admin_only:
            assert cmd.default_permissions is not None and cmd.default_permissions.administrator, cmd.name
