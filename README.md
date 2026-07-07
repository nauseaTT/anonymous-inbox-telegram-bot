<div align="center">

# 🎭 Anonymous Inbox Bot

**A production-grade, self-hostable Telegram bot for two-way anonymous messaging.**

Built on [aiogram 3](https://docs.aiogram.dev/) · Async SQLAlchemy 2 · SQLite · Fully Dockerized

[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.28-2CA5E0.svg)](https://docs.aiogram.dev/)
[![Docker](https://img.shields.io/badge/docker-ready-2496ED.svg)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/tests-43%20passing-brightgreen.svg)](#-testing)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

</div>

---

## 📑 Table of contents

- [🚀 Deployment](#-deployment)
  - [Option 1 — One-command install (recommended)](#option-1--one-command-install-recommended)
  - [Option 2 — Docker Compose](#option-2--docker-compose)
  - [Option 3 — Plain Docker](#option-3--plain-docker)
  - [Option 4 — Local Python (no Docker)](#option-4--local-python-no-docker)
  - [Configuration reference](#-configuration-reference)
  - [Updating & maintenance](#-updating--maintenance)
- [✨ About the project](#-about-the-project)
- [🧩 Commands](#-commands)
- [🗂️ Project structure](#️-project-structure)
- [🧪 Testing](#-testing)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 🚀 Deployment

You only need three things before you start:

| What | Where to get it |
|------|-----------------|
| **`BOT_TOKEN`** | Talk to [@BotFather](https://t.me/BotFather) → `/newbot` |
| **`OWNER_ID`** | Your numeric Telegram ID from [@userinfobot](https://t.me/userinfobot) |
| **`BOT_USERNAME`** | The username you chose in BotFather (without the `@`) |

### Option 1 — One-command install (recommended)

The fastest way to go from zero to a running bot. The installer clones the repo,
asks you for your token/owner ID interactively, writes the `.env`, and brings the
bot up with Docker Compose (falling back to a local virtualenv if Docker is absent).

```bash
curl -fsSL https://raw.githubusercontent.com/nauseaTT/anonymous-inbox-telegram-bot/main/install.sh -o install.sh && bash install.sh
```

That's it — open Telegram and send `/start` to your bot. 🎉

### Option 2 — Docker Compose

```bash
git clone https://github.com/nauseaTT/anonymous-inbox-telegram-bot.git
cd anonymous-inbox-telegram-bot

cp .env.example .env         # then edit .env: BOT_TOKEN, OWNER_ID, BOT_USERNAME
docker compose up -d --build

docker compose logs -f       # watch it come online
```

The SQLite database is stored in a named Docker volume (`anon_inbox_data`), so it
**survives rebuilds and restarts**. To stop the bot: `docker compose down`.

### Option 3 — Plain Docker

```bash
docker build -t anon-inbox-bot .

docker run -d --name anon-inbox-bot --restart unless-stopped \
  --env-file .env \
  -v anon_inbox_data:/data \
  anon-inbox-bot
```

### Option 4 — Local Python (no Docker)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # fill in BOT_TOKEN, OWNER_ID, BOT_USERNAME
python main.py
```

> **Tip:** For a long-running local deployment, wrap `python main.py` in a
> `systemd` service or a process manager like `pm2`/`supervisor`.

### 🔧 Configuration reference

All settings live in `.env` (copy from [`.env.example`](.env.example)):

| Variable | Required | Default | Description |
|----------|:--------:|---------|-------------|
| `BOT_TOKEN` | ✅ | — | Bot token from @BotFather |
| `OWNER_ID` | ✅ | — | Super-admin numeric Telegram ID |
| `BOT_USERNAME` | ✅ | `AnonInboxBot` | Bot username (no `@`) — used to build share links |
| `DATABASE_URL` | | `sqlite+aiosqlite:///./anon_inbox.db` | SQLAlchemy async URL (Docker uses `/data/anon_inbox.db`) |
| `DEFAULT_LANG` | | `fa` | Default UI language: `fa` or `en` |
| `RATE_LIMIT_PER_MINUTE` | | `12` | Sliding-window anti-spam limit |
| `RATE_LIMIT_BURST` | | `4` | Burst allowance before throttling |
| `REFERRAL_REWARD` | | `5` | Credits granted per successful referral |
| `DISABLE_LINK_PREVIEWS` | | `true` | Hide link previews in bot messages |
| `SHOW_CAPTION_ABOVE_MEDIA` | | `true` | Cleaner media+caption layout |
| `ALLOW_PAID_BROADCAST` | | `false` | Faster broadcasts using Telegram Stars |
| `MESSAGE_EFFECT_ID` | | — | Optional private-chat message effect |
| `LOG_LEVEL` | | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |

### 🔄 Updating & maintenance

```bash
# Re-running the installer updates the checkout and rebuilds:
bash install.sh

# Or manually with Compose:
git pull
docker compose up -d --build

# View logs / restart / stop
docker compose logs -f
docker compose restart
docker compose down
```

---

## ✨ About the project

**Anonymous Inbox Bot** lets anyone receive anonymous messages through a personal
share link (`t.me/YourBot?start=<code>`). Senders stay anonymous; recipients can
reply back **without ever revealing identities** — a private, two-way anonymous
channel that lives entirely inside Telegram.

It is engineered for real, at-scale deployments: race-safe database writes,
crash-proof middleware, graceful shutdown, and a clean localized UX in Persian
and English.

### Highlights

- 🔗 **Personal anonymous links** — share `?start=<code>` and receive messages
- 💬 **Two-way anonymous replies** — reply via button or native Telegram reply
- 📷 **All media types** — text, photo, video, voice, audio, document & sticker (via `copy_message`)
- 🚫 **Per-user block list** with inline management (view + one-tap unblock)
- 👀 **Exactly-once "Seen" receipts** — atomic DB update, no double counts
- 👁 **Reveal sender** — admins/owner only
- 👑 **Inline admin panel** — stats, broadcast, ban/unban, sponsors, promo button, manage admins
- 📣 **Forced-join** channels / groups before use
- 🎁 **Referral system** with race-safe, double-credit-proof crediting
- 🌐 **Bilingual UI** — Persian + English with proper translation fallback
- ⏳ **Anti-spam** — sliding-window + burst-aware rate limiting
- ✍️ **Custom welcome message** per user
- ♻️ **Rotate share link** — regenerate your code instantly if it leaks
- 🛡️ **ErrorGuard middleware** — a single bad update never kills the dispatcher
- 🛑 **Graceful shutdown** — SIGINT/SIGTERM aware, polling drained, owner notified
- 🗄️ **SQLite hardening** — foreign keys enforced, WAL journaling, `NORMAL` sync

### Tech stack

- **[aiogram 3.28](https://docs.aiogram.dev/)** — modern async Telegram Bot framework
- **SQLAlchemy 2 (async)** + **aiosqlite** — typed ORM with async sessions
- **pydantic-settings** — strongly-typed, validated configuration
- **Docker / Docker Compose** — reproducible, one-command deployment

---

## 🧩 Commands

**For everyone**

| Command | What it does |
|---------|--------------|
| `/start` | Open the main menu |
| `/start <share_code>` | Send an anonymous message to that user |
| `/start ref_<inviter_id>` | Join via a referral link |
| `/link` | Get / copy / rotate your anonymous link |
| `/language` | Switch UI language |
| `/help` | Quick help |
| `/cancel` | Cancel the current action |

**For admins / owner** (only visible to them)

| Command | What it does |
|---------|--------------|
| `/admin` | Open the inline admin panel |
| `/stats` | Quick one-line stats snapshot |
| `/userinfo <tg_id>` | Full profile of any user |

---

## 🗂️ Project structure

```text
anonymous-inbox-telegram-bot/
├── install.sh              # one-command interactive installer
├── Dockerfile              # production container image
├── docker-compose.yml      # one-command Docker deployment
├── .dockerignore
├── .env.example            # configuration template
├── main.py                 # entry point (graceful shutdown, signals, command menu)
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── bot/
│   ├── config.py           # pydantic settings
│   ├── database/           # async SQLAlchemy engine, models, repository
│   ├── handlers/           # start, anon_message, settings, admin
│   ├── keyboards/          # colored inline keyboards
│   ├── locales/            # fa + en translations
│   ├── middlewares/        # error_guard, rate_limit, user_ctx
│   └── utils/              # forced_join, lifecycle, telegram_ui
└── tests/                  # 43 tests (unit + integration + production scenarios)
```

---

## 🧪 Testing

```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check .        # lint
pytest -q           # 43 passing
```

The suite covers config validation, keyboards, translations, rate limiting,
the repository layer, forced-join logic, bootstrap, and full end-to-end
Telegram conversation scenarios against a fake bot.

---

## 🤝 Contributing

Issues and pull requests are welcome. Please make sure `ruff check .` and
`pytest -q` pass before opening a PR.

---

## 📄 License

Released under the [MIT License](LICENSE).

<div align="center">
<sub>Made with 🦊 by <b>nauseatt</b></sub>
</div>
