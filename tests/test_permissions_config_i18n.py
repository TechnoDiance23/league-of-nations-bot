import json
import subprocess
import sys
from pathlib import Path

import discord
import pytest

from cogs.core import is_guild_admin
from cogs.delegation import is_secretariat_or_admin, is_secretary_general_or_admin
from cogs.tickets import _is_ticket_staff
from cogs.voting import can_manage_vote
from utils import config as config_mod
from utils import i18n
from utils.constants import ROLE_SG, classify_office_role, effective_role_names
from utils.storage import delegates_storage

ROOT = Path(__file__).resolve().parent.parent


def test_plain_member_has_no_privileges(fakes, guild):
    m = fakes.Member(10, guild)
    for check in (is_secretariat_or_admin, is_secretary_general_or_admin, _is_ticket_staff, is_guild_admin):
        assert not check(m), check.__name__
    assert not can_manage_vote(m, "999")


def test_owner_admin_and_sg_role_have_privileges(fakes, guild):
    owner = fakes.Member(guild.owner_id, guild)
    admin = fakes.Member(11, guild, administrator=True)
    sg = fakes.Member(12, guild, roles=[fakes.Role(1, ROLE_SG)])
    assert is_secretariat_or_admin(owner) and is_guild_admin(owner)
    assert is_secretariat_or_admin(admin) and is_guild_admin(admin)
    assert is_secretary_general_or_admin(sg) and can_manage_vote(sg, "999")
    assert not is_guild_admin(sg)


def test_vote_author_can_close_own_vote(fakes, guild):
    assert can_manage_vote(fakes.Member(13, guild), "13")


def test_office_code_grants_privilege(fakes, guild):
    delegates_storage.set("14", {"office_code": "SG"})
    assert is_secretariat_or_admin(fakes.Member(14, guild))


def test_pinned_role_ids_reject_lookalike_roles(fakes, guild, set_config):
    real = fakes.Role(111, ROLE_SG)
    fake = fakes.Role(222, ROLE_SG)
    legacy_fake = fakes.Role(333, "🏛️ MC Genel Sekreteri")
    impostor = fakes.Member(20, guild, roles=[fake, legacy_fake])
    holder = fakes.Member(21, guild, roles=[real])
    assert ROLE_SG in effective_role_names(impostor)  # without pinning names are trusted
    set_config({"guilds": {str(guild.id): {"role_ids": {"secretary_general": 111}}}})
    assert effective_role_names(impostor) == set()
    assert ROLE_SG in effective_role_names(holder)
    assert not is_secretary_general_or_admin(impostor)
    assert is_secretary_general_or_admin(holder)


@pytest.mark.parametrize(
    ("duty", "code"),
    [("Dışişleri Bakanı", "FM"), ("Secretary-General", "SG"), ("Görevim yok", "Vatandaş"), ("Yedek Temsilci", "Yedek"), ("Prime Minister", "Pres.")],
)
def test_duty_classifier(duty, code):
    assert classify_office_role(duty)["code"] == code


def test_role_name_overrides_keep_old_name_as_alias():
    from utils.constants import _BASE_ROLE_SPECS, ROLE_KEYS, _apply_role_name_overrides

    specs = _apply_role_name_overrides(_BASE_ROLE_SPECS, {"secretary_general": "Secretary-General"})
    assert specs[0][0] == "Secretary-General"
    assert _BASE_ROLE_SPECS[0][0] in specs[0][2]
    assert len(ROLE_KEYS) == len(specs)


# ----------------------------------------------------------------- config ---
def test_config_defaults_have_no_server_ids():
    cfg = config_mod.load_config("/nonexistent.json")
    assert cfg["guilds"] == {} and cfg["security"]["allowed_guild_ids"] == []
    assert cfg["locale"]["default"] == "en"


def test_config_file_merge_comments_and_env(tmp_path, monkeypatch):
    path = tmp_path / "bot.json"
    path.write_text(json.dumps({"_comment": "x", "branding": {"charter_code": "CH-1", "_comment": "y"}, "guilds": {"5": {"locale": "tr"}}}))
    monkeypatch.setenv("TRANSLATION_LLM_URL", "http://127.0.0.1:1/completion")
    monkeypatch.setenv("ALLOWED_GUILD_IDS", "5, 6")
    cfg = config_mod.load_config(str(path))
    assert cfg["branding"]["charter_code"] == "CH-1" and "_comment" not in cfg["branding"]
    assert cfg["branding"]["bot_name"] == "League of Nations Bot"  # default kept
    assert cfg["translation"]["llm_url"] == "http://127.0.0.1:1/completion"
    assert cfg["security"]["allowed_guild_ids"] == [5, 6]


def test_invalid_config_fails_loudly(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{ nope")
    with pytest.raises(RuntimeError):
        config_mod.load_config(str(path))


def test_example_config_is_valid():
    cfg = config_mod.load_config(str(ROOT / "config" / "bot.example.json"))
    assert "111111111111111111" in cfg["guilds"]


def test_guild_allow_list(set_config):
    assert config_mod.is_guild_allowed(123)
    set_config({"security": {"allowed_guild_ids": [5]}})
    assert config_mod.is_guild_allowed(5) and not config_mod.is_guild_allowed(6)


def test_guild_config_merge(set_config):
    set_config({"guilds": {"5": {"translation": {"bridge_language": "tr"}}}})
    assert config_mod.guild_config(5)["translation"]["bridge_language"] == "tr"
    assert config_mod.guild_config(6)["translation"]["bridge_language"] == "en"


# ------------------------------------------------------------------- i18n ---
def test_catalogues_have_identical_keys():
    en = json.loads((ROOT / "locales" / "en.json").read_text())
    tr = json.loads((ROOT / "locales" / "tr.json").read_text())
    assert set(en) == set(tr)


def test_translation_fallbacks():
    assert i18n.t("error.admin_only", "en").startswith("⛔ Only")
    assert i18n.t("error.admin_only", "tr").startswith("⛔ Bu komutu")
    assert i18n.t("error.admin_only", "xx") == i18n.t("error.admin_only", "en")
    assert i18n.t("missing.key", "en") == "missing.key"
    assert "5" in i18n.t("error.cooldown", "en", seconds=5)


def test_locale_resolution(fakes, guild):
    user = fakes.Member(1, guild)
    assert i18n.resolve_locale(fakes.interaction(user, guild, locale="tr")) == "tr"
    assert i18n.resolve_locale(fakes.interaction(user, guild, locale="de")) == "en"
    config_mod.set_guild_locale(guild.id, "tr")
    assert i18n.resolve_locale(fakes.interaction(user, guild, locale="en-US")) == "tr"
    with pytest.raises(ValueError):
        config_mod.set_guild_locale(guild.id, "xx")


def test_command_translator():
    tr = i18n.CommandTranslator()
    assert tr.translate_sync("oylama", discord.Locale.american_english) == "vote"
    assert tr.translate_sync("oylama", discord.Locale.german) == "vote"
    assert tr.translate_sync("oylama", discord.Locale.turkish) is None
    assert tr.translate_sync("unknown-string", discord.Locale.british_english) is None


# ------------------------------------------------------------------- main ---
def _run(code_or_args, env_extra=None):
    import os

    env = {k: v for k, v in os.environ.items() if k != "DISCORD_TOKEN"}
    env.update(env_extra or {})
    return subprocess.run([sys.executable, *code_or_args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)


def test_main_imports_without_token():
    result = _run(["-c", "import main; print('ok')"])
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout


def test_main_exits_cleanly_without_token():
    result = _run(["main.py"], {"DISCORD_TOKEN": ""})
    assert result.returncode == 1
    assert "DISCORD_TOKEN" in result.stderr
