"""Minimal localisation layer.

* Message catalogues live in ``locales/<lang>.json`` (flat ``key -> text`` maps,
  ``str.format`` placeholders). English is the default and the fallback.
* :func:`resolve_locale` picks the language for an interaction: an explicit
  guild setting (``/bot-dili`` or ``guilds.<id>.locale`` in the config file)
  wins; otherwise the user's Discord client language is used if supported;
  otherwise the deployment default (``locale.default``, English by default).
* :class:`CommandTranslator` feeds Discord's native command localisation. Slash
  command base names stay Turkish for backwards compatibility (existing users,
  panels and documentation refer to them), while every non-Turkish Discord
  client sees the English names/descriptions from ``locales/commands.en.json``.

Many long-standing in-panel texts are still bilingual Turkish/English strings
inside the cogs; new and infrastructure-level messages go through :func:`t`.
"""

from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from typing import Any

import discord
from discord import app_commands

from utils.config import get_config, guild_config

log = logging.getLogger("LeagueOfNationsBot.I18n")

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCALES_DIR = os.path.join(_PROJECT_ROOT, "locales")
FALLBACK_LOCALE = "en"


@lru_cache(maxsize=None)
def _catalog(lang: str) -> dict[str, str]:
    path = os.path.join(LOCALES_DIR, f"{lang}.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return {k: v for k, v in data.items() if not k.startswith("_")}


def supported_locales() -> list[str]:
    return list(get_config()["locale"]["supported"])


def t(key: str, locale: str | None = None, **kwargs: Any) -> str:
    """Translate ``key`` into ``locale`` with English and the key itself as fallbacks."""
    for lang in (locale, get_config()["locale"]["default"], FALLBACK_LOCALE):
        if lang and key in _catalog(lang):
            text = _catalog(lang)[key]
            try:
                return text.format(**kwargs) if kwargs else text
            except (KeyError, IndexError, ValueError):
                log.warning("Bad placeholders for %s/%s", lang, key)
                return text
    log.debug("Missing translation key %s", key)
    return key


def _short(locale_value: str | None) -> str | None:
    if not locale_value:
        return None
    return str(locale_value).split("-", 1)[0].lower()


def explicit_guild_locale(guild_id: int | None) -> str | None:
    """Locale explicitly chosen for a guild (runtime setting or config), else None."""
    from utils.storage import guild_settings_storage

    if guild_id is None:
        return None
    supported = supported_locales()
    runtime = (guild_settings_storage.get(str(guild_id), {}) or {}).get("locale")
    if runtime in supported:
        return runtime
    configured = guild_config(guild_id).get("locale")
    return configured if configured in supported else None


def resolve_locale(interaction: discord.Interaction | None = None, guild_id: int | None = None) -> str:
    if interaction is not None and guild_id is None:
        guild_id = getattr(interaction, "guild_id", None)
    chosen = explicit_guild_locale(guild_id)
    if chosen:
        return chosen
    if interaction is not None:
        user_lang = _short(getattr(getattr(interaction, "locale", None), "value", None))
        if user_lang in supported_locales():
            return user_lang
    return get_config()["locale"]["default"]


def ti(interaction: discord.Interaction, key: str, **kwargs: Any) -> str:
    """Shorthand: translate for the locale resolved from ``interaction``."""
    return t(key, resolve_locale(interaction), **kwargs)


@lru_cache(maxsize=None)
def _command_catalog(lang: str) -> dict[str, str]:
    path = os.path.join(LOCALES_DIR, f"commands.{lang}.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return {k: v for k, v in data.items() if not k.startswith("_")}


class CommandTranslator(app_commands.Translator):
    """Provide English command metadata to every non-Turkish Discord locale."""

    BASE_LANGUAGE = "tr"

    async def translate(
        self,
        string: app_commands.locale_str,
        locale: discord.Locale,
        context: app_commands.TranslationContext,
    ) -> str | None:
        return self.translate_sync(string.message, locale)

    def translate_sync(self, message: str, locale: discord.Locale) -> str | None:
        if _short(locale.value) == self.BASE_LANGUAGE:
            return None
        from utils.branding import CHARTER_CODE

        catalog = _command_catalog("en")
        found = catalog.get(message)
        if found is None and CHARTER_CODE and CHARTER_CODE in message:
            found = catalog.get(message.replace(CHARTER_CODE, "{charter}"))
        if found is None:
            return None
        return found.replace("{charter}", CHARTER_CODE)
