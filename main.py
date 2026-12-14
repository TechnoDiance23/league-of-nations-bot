"""League of Nations Bot - entry point.

Importing this module has no side effects beyond defining the bot factory, so
tests and tooling can import it without a token. Run ``python main.py`` to
start the bot (``DISCORD_TOKEN`` must be set, e.g. via ``.env``).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import urllib.request

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

# Load .env before project modules read configuration from the environment.
load_dotenv()

from utils.branding import PRESENCE_TEXT  # noqa: E402
from utils.config import get_config, is_guild_allowed  # noqa: E402
from utils.i18n import CommandTranslator, ti  # noqa: E402

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("LeagueOfNationsBot")

INITIAL_EXTENSIONS = [
    "cogs.core",
    "cogs.voting",
    "cogs.assembly",
    "cogs.delegation",
    "cogs.resolutions",
    "cogs.embassies",
    "cogs.ambassadors",
    "cogs.translation",
    "cogs.summits",
    "cogs.treaties_icj",
    "cogs.announcements",
    "cogs.tickets",
    "cogs.applications",
    "cogs.chat_guard",
    "cogs.moderation",
]

_TRUE = ("1", "true", "yes", "on")


def build_intents(token: str | None = None) -> discord.Intents:
    """Return gateway intents.

    ``message_content`` is enabled by default (translation, chat guard and
    moderation read message text). ``members`` is only enabled when
    ``ENABLE_PRIVILEGED_INTENTS=1`` *and* the application really has the
    Server Members intent, so a misconfigured portal does not crash login.
    """
    intents = discord.Intents.default()
    if os.getenv("ENABLE_MESSAGE_CONTENT_INTENT", "1").lower() in _TRUE:
        intents.message_content = True
    if os.getenv("ENABLE_PRIVILEGED_INTENTS", "0").lower() in _TRUE and token:
        intents.message_content = True
        try:
            req = urllib.request.Request(
                "https://discord.com/api/v10/oauth2/applications/@me",
                headers={"Authorization": f"Bot {token}", "User-Agent": "DiscordBot (https://discord.com, 1.0)"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310 - fixed https URL
                app_info = json.loads(resp.read().decode("utf-8"))
            flags = int(app_info.get("flags", 0))
            # GATEWAY_GUILD_MEMBERS (1 << 14) or GATEWAY_GUILD_MEMBERS_LIMITED (1 << 15)
            if flags & ((1 << 14) | (1 << 15)):
                intents.members = True
                logger.info("Server Members intent verified and enabled (app flags=%s).", flags)
            else:
                logger.warning(
                    "ENABLE_PRIVILEGED_INTENTS=1 but the Server Members intent is disabled in the "
                    "Developer Portal (flags=%s); starting without it.",
                    flags,
                )
        except Exception as exc:  # network errors must not prevent start-up
            logger.warning("Privileged intent pre-check failed (%s); starting without members intent.", exc)
    return intents


class LeagueOfNationsBot(commands.Bot):
    def __init__(self, intents: discord.Intents | None = None):
        super().__init__(
            command_prefix=commands.when_mentioned_or(os.getenv("COMMAND_PREFIX", "!")),
            intents=intents or build_intents(),
            help_command=None,
            # User-supplied text (names, titles) must never ping @everyone/@here.
            # Announcements that intentionally ping pass allowed_mentions explicitly.
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=True, users=True, replied_user=True),
        )
        self._guild_commands_synced: set[int] = set()
        self._global_cleared: bool = False
        self._backup_task: asyncio.Task | None = None
        self.failed_extensions: dict[str, str] = {}
        self.tree.on_error = self.on_app_command_error
        self.tree.interaction_check = self._global_interaction_check

    async def setup_hook(self):
        await self.tree.set_translator(CommandTranslator())
        for ext in INITIAL_EXTENSIONS:
            try:
                await self.load_extension(ext)
                logger.info("Loaded extension: %s", ext)
            except Exception as exc:
                self.failed_extensions[ext] = repr(exc)
                logger.exception("Failed to load extension %s", ext)
        logger.info(
            "Registered %d slash command templates (guild sync runs on ready).",
            len(self.tree.get_commands()),
        )
        backup_cfg = get_config()["backup"]
        if os.getenv("LON_DISABLE_BACKUPS", "0").lower() not in _TRUE and (
            backup_cfg.get("on_startup") or backup_cfg.get("interval_hours")
        ):
            self._backup_task = asyncio.create_task(self._backup_loop(backup_cfg))

    async def _backup_loop(self, cfg: dict):
        from utils.backup import create_backup

        keep = int(cfg.get("keep") or 0) or None
        interval = float(cfg.get("interval_hours") or 0) * 3600
        run_now = bool(cfg.get("on_startup"))
        while True:
            if run_now:
                try:
                    path = await asyncio.to_thread(create_backup, keep=keep)
                    logger.info("Data backup written to %s", path)
                except Exception:
                    logger.exception("Automatic data backup failed")
            if interval <= 0:
                return
            run_now = True
            await asyncio.sleep(interval)

    async def close(self):
        if self._backup_task:
            self._backup_task.cancel()
        await super().close()

    async def _global_interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.guild_id is None or is_guild_allowed(interaction.guild_id)

    async def _sync_guild(self, guild: discord.Guild):
        if guild.id in self._guild_commands_synced:
            return
        self._guild_commands_synced.add(guild.id)
        try:
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            logger.info("Synced %d slash commands to guild %s (%s).", len(synced), guild.name, guild.id)
        except Exception:
            self._guild_commands_synced.discard(guild.id)
            logger.exception("Failed to sync guild slash commands for %s", guild.id)

    async def on_ready(self):
        logger.info("Logged in as %s (%s)", self.user, getattr(self.user, "id", None))
        logger.info("Connected to %d guild(s).", len(self.guilds))
        for guild in list(self.guilds):
            if not is_guild_allowed(guild.id):
                logger.warning("Guild %s (%s) is not in security.allowed_guild_ids; leaving.", guild.name, guild.id)
                await guild.leave()
                continue
            await self._sync_guild(guild)
        if len(self.guilds) > 1:
            logger.warning(
                "Connected to %d guilds. Game data (delegates, countries, votes...) is stored per "
                "deployment, not per guild; run one bot instance per community.",
                len(self.guilds),
            )
        if not self._global_cleared and self.application_id:
            self._global_cleared = True
            try:
                # Commands are registered per guild; remove stale global copies to avoid duplicates.
                await self.http.bulk_upsert_global_commands(self.application_id, [])
                logger.info("Cleared duplicate global slash command cache.")
            except Exception as exc:
                logger.warning("Could not clear global command cache: %s", exc)
        try:
            await self.change_presence(
                activity=discord.Activity(type=discord.ActivityType.watching, name=PRESENCE_TEXT[:128])
            )
        except Exception:
            logger.debug("Could not set presence", exc_info=True)

    async def on_guild_join(self, guild: discord.Guild):
        if not is_guild_allowed(guild.id):
            logger.warning("Joined non-allowed guild %s (%s); leaving.", guild.name, guild.id)
            await guild.leave()
            return
        await self._sync_guild(guild)

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        logger.error("Prefix command error: %s", error)

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CommandOnCooldown):
            msg = ti(interaction, "error.cooldown", seconds=f"{error.retry_after:.0f}")
        elif isinstance(error, app_commands.CheckFailure):
            msg = ti(interaction, "error.not_allowed")
        else:
            logger.error(
                "Slash command error on /%s (user=%s, guild=%s)",
                getattr(interaction.command, "name", "unknown"),
                getattr(interaction.user, "id", None),
                interaction.guild_id,
                exc_info=error,
            )
            # Never echo exception details to users; they are in the log.
            msg = ti(interaction, "error.generic", error=type(getattr(error, "original", error)).__name__)
        try:
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
        except Exception:
            logger.debug("Could not deliver error message", exc_info=True)


def create_bot(intents: discord.Intents | None = None) -> LeagueOfNationsBot:
    return LeagueOfNationsBot(intents=intents)


def main() -> int:
    token = (os.getenv("DISCORD_TOKEN") or "").strip()
    if not token:
        logger.error("DISCORD_TOKEN is not set (environment or .env file).")
        return 1
    bot = create_bot(build_intents(token))
    bot.run(token, log_handler=None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
