"""Core commands: help, one-command server setup and bot language."""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from utils.branding import CHARTER_CODE, ORG_NAME_EN, ORG_NAME_TR
from utils.config import set_guild_locale
from utils.i18n import resolve_locale, supported_locales, t, ti
from utils.server_setup import run_auto_setup

log = logging.getLogger("LeagueOfNationsBot.Core")

HELP_SECTIONS = ("voting", "gazette", "missions", "translation", "charter", "floor")
LANGUAGE_NAMES = {"en": "English", "tr": "Türkçe"}


def is_guild_admin(member: object) -> bool:
    """Guild owner or a member with the Administrator permission."""
    if not isinstance(member, discord.Member):
        return False
    return member.id == member.guild.owner_id or member.guild_permissions.administrator


def build_help_embed(locale: str) -> discord.Embed:
    org = ORG_NAME_TR if locale == "tr" else ORG_NAME_EN
    embed = discord.Embed(
        title=t("help.title", locale, org=org),
        description=t("help.description", locale, org=org),
        colour=0x0B1F3A,
    )
    for section in HELP_SECTIONS:
        embed.add_field(
            name=t(f"help.{section}.name", locale),
            value=t(f"help.{section}.value", locale)[:1024],
            inline=False,
        )
    embed.set_footer(text=t("help.footer", locale, org=org))
    return embed


class CoreCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="yardim", description="Tüm komutları ve rehberi gösterir / Show all commands and user guide")
    async def cmd_help(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=build_help_embed(resolve_locale(interaction)))

    @app_commands.command(
        name="otomatik-kurulum",
        description=f"Tek komutta tüm {CHARTER_CODE} rollerini, metin/ses kanallarını, izinleri ve panelleri kurar",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.checks.cooldown(1, 300, key=lambda i: i.guild_id)
    @app_commands.describe(eski_odalar="Önceki boş/varsayılan odaların ve boş kategorilerin nasıl düzenleneceğini seçin")
    @app_commands.choices(
        eski_odalar=[
            app_commands.Choice(name="🧹 Boş Eski Odaları Temizle & Düzenle (Önerilen)", value="clean"),
            app_commands.Choice(name="📦 Tüm Eski Odalara Dokunma (Sadece Ekle/Güncelle)", value="keep"),
        ]
    )
    async def cmd_auto_setup(
        self,
        interaction: discord.Interaction,
        eski_odalar: app_commands.Choice[str] | None = None,
    ):
        if not is_guild_admin(interaction.user):
            return await interaction.response.send_message(ti(interaction, "error.admin_only"), ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        clean_mode = (eski_odalar.value if eski_odalar else "clean") == "clean"
        result = await run_auto_setup(interaction.guild, clean_empty_legacy=clean_mode)
        ch = result["ch_by_key"]
        loc = resolve_locale(interaction)

        def mention(key: str) -> str:
            return ch[key].mention if key in ch else "—"

        embed = discord.Embed(
            title=t("setup.done.title", loc),
            description=t(
                "setup.done.description",
                loc,
                roles=result["roles_count"],
                charter=CHARTER_CODE,
                announcements=mention("duyurular-announcements"),
                gazette=mention("resmi-gazete-official-gazette"),
                audit=mention("denetim-kaydi-audit-log"),
                ticket_log=mention("ticket-log-archive"),
            ),
            colour=0x10B981,
        )
        none = t("common.none", loc)
        embed.add_field(name=t("setup.done.text", loc), value="\n".join(result["text_summary"])[:1024] or none, inline=True)
        embed.add_field(name=t("setup.done.voice", loc), value="\n".join(result["voice_summary"])[:1024] or none, inline=True)
        embed.add_field(name=t("setup.done.panels", loc), value=", ".join(result["panels_status"])[:1024] or none, inline=False)
        if result["cleaned"]:
            embed.add_field(name=t("setup.done.cleaned", loc), value=", ".join(result["cleaned"][:20])[:1024], inline=False)
        if result["preserved"]:
            embed.add_field(name=t("setup.done.preserved", loc), value=", ".join(result["preserved"][:20])[:1024], inline=False)
        await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="bot-dili", description="Botun bu sunucudaki varsayılan dilini ayarlar / Set the bot language for this server")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(dil="Dil / Language")
    @app_commands.choices(
        dil=[app_commands.Choice(name="English", value="en"), app_commands.Choice(name="Türkçe", value="tr")]
    )
    async def cmd_bot_language(self, interaction: discord.Interaction, dil: app_commands.Choice[str]):
        if not is_guild_admin(interaction.user):
            return await interaction.response.send_message(ti(interaction, "error.admin_only"), ephemeral=True)
        if dil.value not in supported_locales():
            return await interaction.response.send_message(ti(interaction, "language.unsupported"), ephemeral=True)
        set_guild_locale(interaction.guild_id, dil.value)
        await interaction.response.send_message(
            t("language.set", dil.value, language=LANGUAGE_NAMES.get(dil.value, dil.value)),
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(CoreCog(bot))
