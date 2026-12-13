# Third-party notices

This repository's own code is MIT-licensed (see [LICENSE](LICENSE)). It does not vendor third-party source code. The components below are installed separately or run as separate services.

## Scope of the MIT licence

The MIT licence in [LICENSE](LICENSE) covers the source code and documentation in this repository written for this project. It does not cover the third-party components and external models listed below, nor the brand assets in `docs/brand/` (see [docs/brand/README.md](docs/brand/README.md)).

## Python dependencies (installed with pip, not included in this repository)

| Package | Use | Licence |
| --- | --- | --- |
| [discord.py](https://github.com/Rapptz/discord.py) | Discord API client | MIT |
| [aiohttp](https://github.com/aio-libs/aiohttp) | HTTP client for translation services | Apache-2.0 (with MIT-licensed parts) |
| [python-dotenv](https://github.com/theskumar/python-dotenv) | `.env` loading | BSD-3-Clause |
| [fasttext-community](https://github.com/munlicode/fasttext-community) *(optional)* | Language identification | MIT (community-maintained fork of Meta's fastText) |
| numpy, requests, tqdm *(optional, via fasttext-community)* | fastText dependencies | BSD-3-Clause / Apache-2.0 / MPL-2.0 and MIT |

Development tools (pytest, pytest-asyncio, ruff, pip-audit) are used only for testing and are not distributed.

## External models and services (not included; you download or run them yourself)

| Component | Licence / terms | Notes |
| --- | --- | --- |
| fastText `lid.176.ftz` language-identification model | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | Download from fasttext.cc; attribution required if you redistribute it |
| [LibreTranslate](https://github.com/LibreTranslate/LibreTranslate) | AGPL-3.0 | Called over HTTP as a separate service; no code included |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) server | MIT | Called over HTTP |
| [Google TranslateGemma](https://huggingface.co/google/translategemma-4b-it) models | Gemma Terms of Use | Accept the terms before downloading |
| OpenAI-compatible hosted APIs | Provider terms | Only used if you configure one |

## Project content with origin notes

| Content | Status |
| --- | --- |
| `utils/profanity.py` | Hand-written regular-expression patterns of common profanity in several languages. No third-party word list is known to have been copied; the origin was not independently verified. |
| `utils/charter_content.py` (default charter text) | Original roleplay text written for the community the bot was first built for. Confirm you hold the rights before redistributing it outside this project; replace it with your own charter if in doubt. |
| `docs/brand/` | © 2026 Mehmet Timur AKGÜL, all rights reserved (see `docs/brand/README.md`). Lettering drawn with the Inter typeface (SIL Open Font License 1.1). |

## Trademarks

Discord is a trademark of Discord Inc. This project is not affiliated with or endorsed by Discord. "League of Nations" refers to the historical organisation as a roleplay theme; no affiliation with any real organisation is implied.
