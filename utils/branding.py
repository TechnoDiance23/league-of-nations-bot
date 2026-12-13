"""Branding values resolved from configuration at import time.

These are deployment-wide (not per guild) because many of them are baked into
module-level texts such as panel titles. Change them in ``config/bot.json`` and
restart the bot.
"""

from __future__ import annotations

from utils.config import get_config

_BRANDING = get_config()["branding"]

BOT_NAME: str = _BRANDING["bot_name"]
ORG_NAME_EN: str = _BRANDING["organization_name"].get("en", "League of Nations")
ORG_NAME_TR: str = _BRANDING["organization_name"].get("tr", ORG_NAME_EN)
CHARTER_CODE: str = _BRANDING["charter_code"]
COMMUNITY_NAME: str = _BRANDING.get("community_name") or ""
COMMUNITY_WEBSITE: str = _BRANDING.get("community_website") or ""
SERVER_DESCRIPTION: str = _BRANDING["server_description"]
PRESENCE_TEXT: str = _BRANDING["presence_text"]
TRANSLATOR_WEBHOOK_NAME: str = _BRANDING["translator_webhook_name"]


def community_label(default: str = "the game") -> str:
    """Human-readable community reference used in RP texts (e.g. "in-game (example.org)")."""
    if COMMUNITY_WEBSITE:
        return COMMUNITY_WEBSITE
    return COMMUNITY_NAME or default
