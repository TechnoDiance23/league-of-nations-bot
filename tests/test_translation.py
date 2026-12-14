import discord

from cogs import translation as tr


class _Room:
    """Minimal TextChannel stand-in (isinstance checks pass via __class__)."""

    def __init__(self, channel_id, guild_id=1000, category_id=None):
        self.id = channel_id
        self.guild = type("G", (), {"id": guild_id})()
        self.category_id = category_id

    @property
    def __class__(self):
        return discord.TextChannel


GUILD_CFG = {
    "guilds": {
        "1000": {
            "translation": {
                "chat_category_id": 900,
                "category_default_languages": ["tr", "en"],
                "bridge_language": "tr",
                "channel_languages": {"501": "fr"},
                "fixed_room_targets": {
                    "502": {"tr": ["en"], "en": ["tr"], "*": ["tr", "en"]},
                    "503": {"fr": ["tr", "en"], "*": ["fr"]},
                },
            }
        }
    }
}


def test_no_hardcoded_server_ids_in_source():
    import inspect

    source = inspect.getsource(tr)
    assert "1570443" not in source and "CHAT_CATEGORY_ID =" not in source


def test_rooms_are_off_without_configuration():
    assert tr._room_settings(_Room(501), {}) == (False, ())


def test_room_settings_resolution_order(set_config):
    set_config(GUILD_CFG)
    assert tr._room_settings(_Room(501), {}) == (True, ("fr",))
    assert tr._room_settings(_Room(777, category_id=900), {}) == (True, ("tr", "en"))
    assert tr._room_settings(_Room(778, category_id=901), {}) == (False, ())
    # Runtime settings from /ceviri-kanali-ekle win over the config file.
    assert tr._room_settings(_Room(501), {"501": "de"}) == (True, ("de",))
    assert tr._room_settings(_Room(501), {"501": "off"}) == (False, ())
    # Other guilds do not inherit this guild's configuration.
    assert tr._room_settings(_Room(501, guild_id=2000), {}) == (False, ())


def test_fixed_room_targets(set_config):
    set_config(GUILD_CFG)
    assert tr._fixed_targets(_Room(502), "tr") == ["en"]
    assert tr._fixed_targets(_Room(502), "en") == ["tr"]
    assert tr._fixed_targets(_Room(502), "de") == ["tr", "en"]
    assert tr._fixed_targets(_Room(503), "fr") == ["tr", "en"]
    assert tr._fixed_targets(_Room(503), "en") == ["fr"]
    assert tr._fixed_targets(_Room(504), "en") is None


def test_llama_and_openai_request_shapes(monkeypatch):
    payload, headers = tr.build_natural_request("Translate:", "hola", url="http://127.0.0.1:8092/completion")
    assert "prompt" in payload and headers is None
    monkeypatch.setattr(tr, "NATURAL_TRANSLATE_API_KEY", "sk-test")
    monkeypatch.setattr(tr, "NATURAL_TRANSLATE_MODEL", "m")
    payload, headers = tr.build_natural_request("Translate:", "hola", url="https://api.example.com/v1/chat/completions")
    assert payload["model"] == "m" and payload["messages"][0]["role"] == "user"
    assert headers == {"Authorization": "Bearer sk-test"}
    # The key is never sent in clear text to a remote host.
    _, headers = tr.build_natural_request("Translate:", "hola", url="http://203.0.113.5/v1/chat/completions")
    assert headers is None
    _, headers = tr.build_natural_request("Translate:", "hola", url="http://localhost:8092/v1/chat/completions")
    assert headers == {"Authorization": "Bearer sk-test"}


def test_parse_natural_response():
    assert tr.parse_natural_response({"content": " Hello ", "stop_type": "eos"}) == "Hello"
    assert tr.parse_natural_response({"content": "Hel", "stop_type": "limit"}) is None
    assert tr.parse_natural_response({"choices": [{"message": {"content": "Hi"}, "finish_reason": "stop"}]}) == "Hi"
    assert tr.parse_natural_response({"choices": [{"message": {"content": "Hi"}, "finish_reason": "length"}]}) is None
    assert tr.parse_natural_response(["bad"]) is None


def test_protected_text_roundtrip():
    text, originals = tr._protect_text("hi <@123> see https://example.com `code`")
    assert "<@123>" not in text and len(originals) == 3
    assert tr._restore_text(text, originals) == "hi <@123> see https://example.com `code`"
    assert tr._restore_text("lost markers", originals) is None
