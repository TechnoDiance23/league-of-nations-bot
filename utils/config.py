"""Deployment and per-guild configuration.

Configuration is resolved in this order (later wins):

1. Built-in defaults (:data:`DEFAULTS`) - generic, contain no server IDs.
2. The JSON file named by ``LON_CONFIG`` (default ``config/bot.json``; see
   ``config/bot.example.json`` for a documented template).
3. Environment variables for operational endpoints (``TRANSLATION_API_URL``,
   ``TRANSLATION_LLM_URL``, ``TRANSLATION_LLM_MODEL``, ``TRANSLATION_LLM_API_KEY``,
   ``LANGUAGE_ID_MODEL_PATH``, ``DEFAULT_LOCALE``, ``ALLOWED_GUILD_IDS``).
4. Runtime guild settings stored with :data:`utils.storage.guild_settings_storage`
   (currently the guild locale, changed with ``/bot-dili``).

Per-guild values live under ``guilds.<guild id>`` in the file and are merged
over the top-level ``guild_defaults`` block by :func:`guild_config`.
"""

from __future__ import annotations

import copy
import json
import logging
import os
from functools import lru_cache
from typing import Any

log = logging.getLogger("LeagueOfNationsBot.Config")

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.abspath(os.getenv("LON_CONFIG") or os.path.join(_PROJECT_ROOT, "config", "bot.json"))

DEFAULTS: dict[str, Any] = {
    "branding": {
        "bot_name": "League of Nations Bot",
        "organization_name": {"en": "League of Nations", "tr": "Milletler Cemiyeti"},
        "charter_code": "MC-KS-001",
        "community_name": "",
        "community_website": "",
        "server_description": (
            "Fictional diplomatic roleplay server. No affiliation with any real state or organisation."
        ),
        "presence_text": "League of Nations RP | /yardim",
        "translator_webhook_name": "League of Nations Translator",
    },
    "locale": {"default": "en", "supported": ["en", "tr"]},
    "roles": {
        # Deployment-wide display-name overrides keyed by role key (see utils.constants.ROLE_KEYS).
        "names": {},
    },
    "governance": {
        "court": {
            # When false a judge who filed a case cannot rule on it (administrators excepted).
            "allow_party_judge": False,
        },
    },
    "security": {
        # Empty list = the bot serves any guild it is invited to.
        "allowed_guild_ids": [],
    },
    "backup": {"on_startup": True, "interval_hours": 24, "keep": 14},
    "translation": {
        "libretranslate_url": "http://127.0.0.1:5000/translate",
        "llm_url": "http://127.0.0.1:8092/completion",
        "llm_model": "",
        "language_id_model_path": "/opt/league-translation/lid.176.ftz",
    },
    "guild_defaults": {
        "locale": None,
        "role_ids": {},
        "translation": {
            "chat_category_id": None,
            "category_default_languages": ["en"],
            "bridge_language": "en",
            "channel_languages": {},
            "fixed_room_targets": {},
        },
    },
    "guilds": {},
}

_ENV_OVERRIDES = {
    "TRANSLATION_API_URL": ("translation", "libretranslate_url"),
    "TRANSLATION_LLM_URL": ("translation", "llm_url"),
    "TRANSLATION_LLM_MODEL": ("translation", "llm_model"),
    "LANGUAGE_ID_MODEL_PATH": ("translation", "language_id_model_path"),
    "DEFAULT_LOCALE": ("locale", "default"),
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def _strip_comments(node: Any) -> Any:
    """Drop ``"_comment"`` keys so example files can be documented inline."""
    if isinstance(node, dict):
        return {k: _strip_comments(v) for k, v in node.items() if not str(k).startswith("_comment")}
    if isinstance(node, list):
        return [_strip_comments(v) for v in node]
    return node


def load_config(path: str | None = None) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULTS)
    path = path or CONFIG_PATH
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("config root must be a JSON object")
            cfg = _deep_merge(cfg, _strip_comments(data))
        except (OSError, ValueError) as exc:
            # A broken config must not start the bot with silently different behaviour.
            raise RuntimeError(f"Invalid configuration file {path}: {exc}") from exc
    for env_name, (section, key) in _ENV_OVERRIDES.items():
        value = os.getenv(env_name)
        if value:
            cfg[section][key] = value
    allowed = os.getenv("ALLOWED_GUILD_IDS")
    if allowed:
        cfg["security"]["allowed_guild_ids"] = [int(x) for x in allowed.replace(";", ",").split(",") if x.strip()]
    if cfg["locale"]["default"] not in cfg["locale"]["supported"]:
        log.warning("Default locale %r is not supported; falling back to 'en'", cfg["locale"]["default"])
        cfg["locale"]["default"] = "en"
    return cfg


@lru_cache(maxsize=1)
def get_config() -> dict[str, Any]:
    return load_config()


def reload_config() -> dict[str, Any]:
    get_config.cache_clear()
    return get_config()


def guild_config(guild_id: int | str | None) -> dict[str, Any]:
    """Return the merged configuration block for ``guild_id``."""
    cfg = get_config()
    merged = copy.deepcopy(cfg["guild_defaults"])
    if guild_id is not None:
        merged = _deep_merge(merged, cfg["guilds"].get(str(guild_id), {}))
    return merged


def is_guild_allowed(guild_id: int | None) -> bool:
    allowed = get_config()["security"]["allowed_guild_ids"]
    return not allowed or (guild_id is not None and int(guild_id) in {int(x) for x in allowed})


def guild_locale(guild_id: int | str | None) -> str:
    """Locale chosen for a guild: runtime setting > config file > deployment default."""
    from utils.storage import guild_settings_storage

    supported = get_config()["locale"]["supported"]
    if guild_id is not None:
        runtime = (guild_settings_storage.get(str(guild_id), {}) or {}).get("locale")
        if runtime in supported:
            return runtime
        configured = guild_config(guild_id).get("locale")
        if configured in supported:
            return configured
    return get_config()["locale"]["default"]


def set_guild_locale(guild_id: int, locale: str) -> None:
    from utils.storage import guild_settings_storage

    if locale not in get_config()["locale"]["supported"]:
        raise ValueError(f"unsupported locale {locale!r}")

    def _mutate(data: dict[str, Any]) -> None:
        entry = data.get(str(guild_id)) or {}
        entry["locale"] = locale
        data[str(guild_id)] = entry

    guild_settings_storage.update(_mutate)
