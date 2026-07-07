# Changelog

## v1.4.0 — Rebrand, Dockerization & one-command deploy

### 🎭 Rebrand
- Project renamed to **Anonymous Inbox Bot** across the entire source tree,
  configuration, translations and documentation.
- Every source file is authored/signed by **nauseatt**.

### 🐳 Deployment
- **Dockerized**: production `Dockerfile` (non-root user, healthcheck, `/data`
  volume for a persistent SQLite database).
- **`docker-compose.yml`** for a one-command, restart-safe deployment with log
  rotation and a named data volume.
- **`install.sh`** — a single-command interactive installer that clones the repo,
  collects `BOT_TOKEN` / `OWNER_ID` / `BOT_USERNAME`, writes `.env`, and deploys
  via Docker Compose (with an automatic local-virtualenv fallback).
- Added `.dockerignore`, `.gitignore` and an MIT `LICENSE`.

### 📚 Docs
- Completely rewritten, GitHub-ready `README.md` — deployment instructions first,
  then a full project overview, configuration reference and command list.

## v1.3.0 — Production-grade hardening

### 🔒 Correctness & safety
- **Atomic referral crediting** (`repo.record_referral_atomic`): a conditional `UPDATE … WHERE referred_by IS NULL` so two concurrent `/start ref_X` calls can't double-credit the inviter.
- **Self-referral rejected** at the repository layer.
- **SQLite foreign keys enforced** via a `connect` listener that issues `PRAGMA foreign_keys=ON`, plus `journal_mode=WAL` and `synchronous=NORMAL` for better concurrency.
- **Promo clear actually removes the rows** (instead of writing empty strings) and invalidates the per-key cache.
- **Stale-state safety**: `/help`, `/language`, `/cancel` all reset any in-progress FSM flow so users can't get stuck.

### 🛡️ Resilience
- New **`ErrorGuardMiddleware`** wraps every handler call. Telegram-specific errors are logged at INFO/WARNING; unexpected exceptions get a full traceback + user/event context. The dispatcher loop never dies on a single bad update.
- **Graceful shutdown** in `main.py`: signal handlers for SIGINT/SIGTERM, polling task drained, owner is notified on online → offline transitions.
- **Bot command menu** (`setMyCommands`) installed per-language and per-admin scope on startup, so users see proper localized command hints in the slash popup, and admins see extra commands like `/stats`, `/userinfo`, `/admin`.

### 💫 New end-user features
- **Rotate share link** (♻️): user can regenerate their anonymous share code if they suspect it leaked. Old link instantly stops working.
- **Blocklist view + inline unblock** (🚫): user can see who they've blocked and unblock with one tap, all from the link screen.

### 🔨 New admin commands
- `/stats` — quick stats one-liner without opening the panel.
- `/userinfo <tg_id>` — full user profile dump (id, name, lang, flags, message counters, join date, last active).

### 📐 Architecture / API
- `repo.regenerate_share_code(tg_id)`
- `repo.record_referral_atomic(new_user_id, inviter_id, reward)`
- `repo.count_blocked_by(owner_id)`, `repo.list_blocked_by(owner_id, limit=50)`
- `bot.utils.lifecycle`: `install_bot_commands`, `notify_owner_startup`, `notify_owner_shutdown`
- `bot.middlewares.ErrorGuardMiddleware`
- `bot.keyboards.blocklist_kb`, extended `share_link_kb(show_rotate=..., show_blocklist=...)`

### 🧪 Tests
- Added `tests/test_production_features.py` with 10 new tests:
  - Atomic referral race (concurrent `gather` of 3 attempts).
  - Self-referral rejection.
  - Rotate share code via inline button (old link invalidated, new link served).
  - Blocklist view, two blocked users, inline unblock works.
  - `/stats` admin-only behavior.
  - `/userinfo` happy path, bad usage, unknown id.
  - `ErrorGuardMiddleware` swallows handler exceptions.
  - SQLite `foreign_keys=ON` and `journal_mode=WAL` verified at runtime.
  - `clear_promo` removes the rows from `bot_settings` and invalidates the cache.
  - `/help` resets stale `waiting_for_message` FSM state.
- Full suite: **38 / 38 passed**, repeated 3 consecutive rounds.
- Bootstrap smoke test (`build_bot()` + `build_dispatcher()` + `init_db()`) verified.

---

## v1.2.1 — Integration testing & router-reattach fix

### 🧪 Realistic scenario testing
Added a complete in-process Telegram simulator (`tests/fake_bot.py`) that drives the
real aiogram dispatcher, real middlewares, real FSM, and real DB — without ever
opening a network connection.

Twelve new end-to-end scenarios covering both happy paths and adversarial flows:

**Round 1 — happy-path scenarios (`test_integration_scenarios.py`):**
1. New user runs `/start <share_code>` → anonymous message delivered with colored action keyboard.
2. Recipient taps Reply → reply routed back to original sender.
3. Recipient blocks sender → subsequent messages silently dropped + sender notified.
4. Seen button → sender notified exactly once (idempotent).
5. Admin / owner Reveal → only admins can see sender identity.
6. Referral deep-link → inviter gets `referral_reward` points, double-credit blocked.

**Round 2 — adversarial / edge-case scenarios (`test_integration_scenarios_v2.py`):**
1. Banned users cannot deliver anything; they get a restriction notice.
2. Self-message via own share link is rejected gracefully.
3. Language switch persists and affects future replies.
4. Recipient's welcome message is shown to anonymous senders (HTML-escaped).
5. `/admin` and `admin:home` are silently ignored for non-admins (no leakage).
6. Recipient who blocked the bot doesn't crash delivery; sender is still served.

### 🐛 Bug fixes uncovered by integration tests
- **Router re-attach error**: `get_main_router()` raised `RuntimeError: Router is already attached to <Router 'root'>`
  on the second call because module-level routers were singletons. Added `reset_routers()` that detaches
  module routers before re-assembling the tree; production behavior is unchanged.

### ✅ Verified
- `ruff check .` — clean.
- `python -m compileall .` — clean.
- `pytest -q` — **28 / 28 passed**, repeated 3 consecutive runs.

---

## v1.2.0 — Telegram Premium UI + performance rewrite

### 🎨 Visual / UX overhaul
- Rebuilt all major inline keyboards with modern **Telegram colored button styles**:
  - `primary` (blue)
  - `success` (green)
  - `danger` (red)
- Main menu, admin panel, forced-join list, per-message actions, and sponsors management now look cleaner and more professional.
- Added **copy-to-clipboard share-link button** for personal link and referral link screens.
- Improved Persian/English texts across the bot to feel more premium and user-friendly.

### 🚀 Telegram-first modernization
- Reworked the project for a **Telegram-first deployment**.
- Upgraded runtime to **aiogram 3.28.2**.
- Added support-ready configuration for recent Telegram Bot API capabilities such as:
  - `InlineKeyboardButton.style`
  - `CopyTextButton`
  - `LinkPreviewOptions`
  - optional `message_effect_id`
  - optional `allow_paid_broadcast`

### ⚙️ Performance and architecture
- Refactored DB engine creation to **lazy initialization** for better testability and runtime flexibility.
- Added DB indexes for hot lookup paths.
- Added lightweight TTL caching for:
  - global bot settings
  - sponsor lists
- Improved broadcast delivery with **batched async sending**.
- Fixed `last_active` updates so dashboard stats are now more accurate.
- Upgraded rate limiting to use both **minute window** and **burst window** control.

### 🔒 Stability and correctness
- Reworked seen-notification persistence to an **atomic exactly-once update**.
- Preserved silent-deny behavior for protected admin areas.
- Kept HTML escaping protections for user-controlled content.
- Kept graceful fallback behavior for non-editable messages.

### 🧪 Testing
- Added automated tests for:
  - Telegram-first config behavior
  - colored inline keyboard rendering
  - share-link copy button
  - promo storage roundtrip
  - seen-notification exact-once logic
  - user activity refresh logic
- Verified with:
  - full Python compile checks
  - `pytest -q`
  - startup smoke test without network calls

### 📦 Dependency updates
- `aiogram==3.28.2`
- Added `requirements-dev.txt` for test tooling

### Files added / updated
- `main.py`
- `requirements.txt`
- `requirements-dev.txt`
- `.env.example`
- `README.md`
- `pytest.ini`
- `tests/`
- `bot/config.py`
- `bot/database/db.py`
- `bot/database/models.py`
- `bot/database/repo.py`
- `bot/handlers/start.py`
- `bot/handlers/admin.py`
- `bot/handlers/anon_message.py`
- `bot/handlers/settings.py`
- `bot/keyboards/inline.py`
- `bot/keyboards/__init__.py`
- `bot/locales/translations.py`
- `bot/middlewares/rate_limit.py`
- `bot/utils/telegram_ui.py`
- `bot/utils/__init__.py`
- `bot/__init__.py`
