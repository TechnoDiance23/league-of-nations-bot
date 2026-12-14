# Chat translation

The translation cog is optional. Without the services below the bot runs normally and simply posts no translations.

## How it works

1. A message in an enabled channel is masked: code blocks, mentions, emoji, URLs and special tokens are replaced by markers so they are never sent for translation and are restored afterwards.
2. The source language is identified with fastText (if installed and the model file exists), then the LibreTranslate `/detect` endpoint.
3. Target languages: the room language, the configured bridge language, the language of the message being replied to and recently active participants' languages (up to three), or the exact targets configured for the room.
4. Each target is translated with the LLM endpoint first and LibreTranslate as fallback. The result is posted through a channel webhook under the author's name (the original is removed) or, if that is not possible, as a reply.

Messages are sent only to the endpoints you configure. With the defaults, all endpoints are on `127.0.0.1`. If you point `TRANSLATION_LLM_URL` at a hosted API, chat messages leave your server; tell your community.

## Services

| Service | Setting | Licence (not bundled) |
| --- | --- | --- |
| [LibreTranslate](https://github.com/LibreTranslate/LibreTranslate) | `TRANSLATION_API_URL` (`/translate`; `/detect` derived) | AGPL-3.0 (run as a separate service; no code is included here) |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) server with e.g. [TranslateGemma](https://huggingface.co/google/translategemma-4b-it) | `TRANSLATION_LLM_URL` ending in `/completion` | llama.cpp: MIT; Gemma models: Gemma Terms of Use |
| Any OpenAI-compatible endpoint | `TRANSLATION_LLM_URL` ending in `/chat/completions`, `TRANSLATION_LLM_MODEL`, `TRANSLATION_LLM_API_KEY` | Provider terms |
| fastText language ID | `pip install -r requirements-translation.txt`, model at `LANGUAGE_ID_MODEL_PATH` | fasttext-community: MIT; `lid.176.ftz` model: CC BY-SA 3.0 |

The API key is read from the environment only and is sent only over HTTPS or to a loopback address.

### fastText model

Download `lid.176.ftz` from the [fastText language identification page](https://fasttext.cc/docs/en/language-identification.html) and set `LANGUAGE_ID_MODEL_PATH`. The model is licensed under CC BY-SA 3.0; it is not included in this repository.

## Channel configuration

- `/translation-enable channel language` and `/translation-disable channel` (admins) store per-channel settings at run time.
- Static defaults per guild live in `config/bot.json` (`guilds.<id>.translation`), see [configuration.md](configuration.md).
