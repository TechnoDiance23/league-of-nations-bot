"""Shared fixtures and lightweight Discord fakes.

The environment is prepared *before* any project module is imported so the
storage singletons point at a throw-away data directory and no real config
file or backup job is used.
"""

from __future__ import annotations

import os
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

_TMP = tempfile.mkdtemp(prefix="lon-tests-")
os.environ["LON_DATA_DIR"] = os.path.join(_TMP, "data")
os.environ["LON_BACKUP_DIR"] = os.path.join(_TMP, "backups")
os.environ["LON_CONFIG"] = os.path.join(_TMP, "no-config.json")
os.environ["LON_DISABLE_BACKUPS"] = "1"
for var in ("DISCORD_TOKEN", "ALLOWED_GUILD_IDS", "DEFAULT_LOCALE", "TRANSLATION_LLM_API_KEY"):
    os.environ.pop(var, None)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import discord  # noqa: E402

import utils.config as config_mod  # noqa: E402
import utils.storage as storage_mod  # noqa: E402


@pytest.fixture(autouse=True)
def clean_storage():
    """Every test starts with empty stores."""
    for value in vars(storage_mod).values():
        if isinstance(value, storage_mod.StorageManager):
            value.write({})
    yield


@pytest.fixture
def set_config():
    """Override configuration for one test: ``set_config({"guilds": {...}})``.

    Writes the overrides to the (otherwise absent) config file and reloads the
    cached configuration, so every module sees the same values.
    """
    import json

    def _apply(overrides: dict):
        with open(config_mod.CONFIG_PATH, "w", encoding="utf-8") as fh:
            json.dump(overrides, fh)
        return config_mod.reload_config()

    yield _apply
    if os.path.exists(config_mod.CONFIG_PATH):
        os.remove(config_mod.CONFIG_PATH)
    config_mod.reload_config()


# --------------------------------------------------------------------------- #
# Fakes
# --------------------------------------------------------------------------- #
class FakeRole:
    def __init__(self, role_id: int, name: str):
        self.id = role_id
        self.name = name
        self.mention = f"<@&{role_id}>"
        self.members = []

    def __repr__(self):
        return f"FakeRole({self.id}, {self.name!r})"


class FakePermissions(SimpleNamespace):
    def __getattr__(self, item):  # unknown permissions default to False
        return False


class FakeGuild:
    def __init__(self, guild_id: int = 1000, owner_id: int = 1, roles=None, text_channels=None):
        self.id = guild_id
        self.owner_id = owner_id
        self.roles = list(roles or [])
        self.text_channels = list(text_channels or [])
        self.members = []
        self.categories = []
        self.name = "Test Guild"
        self.me = SimpleNamespace(id=999)

    def get_member(self, user_id):
        return next((m for m in self.members if m.id == user_id), None)

    def get_channel(self, channel_id):
        return next((c for c in self.text_channels if c.id == channel_id), None)

    async def fetch_member(self, user_id):
        member = self.get_member(user_id)
        if member is None:
            raise discord.NotFound(MagicMock(status=404), "not found")
        return member


class FakeMember:
    """Stand-in for discord.Member; ``isinstance(x, discord.Member)`` is made true via __class__."""

    def __init__(self, user_id: int, guild: FakeGuild, roles=None, administrator=False, **perms):
        self.id = user_id
        self.guild = guild
        self.roles = list(roles or [])
        self.bot = False
        self.display_name = f"user{user_id}"
        self.name = self.display_name
        self.mention = f"<@{user_id}>"
        self.guild_permissions = FakePermissions(administrator=administrator, **perms)
        guild.members.append(self)

    @property
    def __class__(self):  # noqa: D401 - make isinstance checks against discord.Member pass
        return discord.Member


class FakeMessage:
    _next_id = 5000

    def __init__(self, channel, content=None, embed=None, author=None):
        FakeMessage._next_id += 1
        self.id = FakeMessage._next_id
        self.channel = channel
        self.content = content or ""
        self.embed = embed
        self.author = author
        self.jump_url = f"https://discord.com/channels/x/{channel.id}/{self.id}"
        self.attachments = []

    async def edit(self, **kwargs):
        return self

    async def delete(self):
        return None


class FakeTextChannel:
    def __init__(self, channel_id: int, name: str, guild: FakeGuild | None = None):
        self.id = channel_id
        self.name = name
        self.guild = guild
        self.mention = f"<#{channel_id}>"
        self.sent: list[dict] = []
        self.category = None
        self.category_id = None
        if guild is not None:
            guild.text_channels.append(self)

    async def send(self, content=None, **kwargs):
        self.sent.append({"content": content, **kwargs})
        return FakeMessage(self, content=content, embed=kwargs.get("embed"))

    async def fetch_message(self, message_id):
        return FakeMessage(self)


def make_interaction(user, guild=None, channel=None, locale="en-US"):
    """Build an Interaction-like object whose response/followup are AsyncMocks."""
    state = {"done": False}

    async def _mark(*args, **kwargs):
        state["done"] = True

    response = SimpleNamespace(
        send_message=AsyncMock(side_effect=_mark),
        defer=AsyncMock(side_effect=_mark),
        send_modal=AsyncMock(side_effect=_mark),
        edit_message=AsyncMock(side_effect=_mark),
        is_done=lambda: state["done"],
    )
    client = SimpleNamespace(add_view=MagicMock(), get_guild=lambda _gid: None, get_channel=lambda _cid: None, get_user=lambda _uid: None)
    return SimpleNamespace(
        user=user,
        guild=guild,
        guild_id=getattr(guild, "id", None),
        channel=channel,
        channel_id=getattr(channel, "id", None),
        response=response,
        followup=SimpleNamespace(send=AsyncMock()),
        client=client,
        locale=SimpleNamespace(value=locale),
        message=None,
    )


@pytest.fixture
def guild():
    return FakeGuild()


@pytest.fixture
def fakes():
    return SimpleNamespace(
        Role=FakeRole,
        Guild=FakeGuild,
        Member=FakeMember,
        TextChannel=FakeTextChannel,
        Message=FakeMessage,
        interaction=make_interaction,
    )
