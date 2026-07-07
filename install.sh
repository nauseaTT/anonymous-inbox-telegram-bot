#!/usr/bin/env bash
# Author: nauseatt
# =============================================================================
#  Anonymous Inbox Bot — one-command installer
#
#  Usage:
#     curl -fsSL https://raw.githubusercontent.com/nauseaTT/anonymous-inbox-telegram-bot/main/install.sh -o install.sh && bash install.sh
#
#  The script will:
#    1. Clone (or update) the repository into ./anonymous-inbox-telegram-bot
#    2. Ask you for BOT_TOKEN, OWNER_ID and BOT_USERNAME and write a .env
#    3. Deploy with Docker Compose if available, otherwise fall back to a
#       local Python virtual environment.
# =============================================================================
set -euo pipefail

# ----------------------------- pretty output --------------------------------
BOLD="$(printf '\033[1m')"; DIM="$(printf '\033[2m')"; RESET="$(printf '\033[0m')"
GREEN="$(printf '\033[32m')"; YELLOW="$(printf '\033[33m')"; RED="$(printf '\033[31m')"; CYAN="$(printf '\033[36m')"

info()  { printf "%s==>%s %s\n" "${CYAN}${BOLD}" "${RESET}" "$*"; }
ok()    { printf "%s✔%s %s\n"  "${GREEN}${BOLD}" "${RESET}" "$*"; }
warn()  { printf "%s!%s %s\n"  "${YELLOW}${BOLD}" "${RESET}" "$*"; }
die()   { printf "%s[x]%s %s
" "${RED}${BOLD}"  "${RESET}" "$*" >&2; exit 1; }

REPO_URL="${REPO_URL:-https://github.com/nauseaTT/anonymous-inbox-telegram-bot.git}"
APP_DIR="${APP_DIR:-anonymous-inbox-telegram-bot}"
BRANCH="${BRANCH:-main}"

banner() {
cat <<'BANNER'
   ___                                                  ____       _
  / _ | ___  ___  ___  __ ____ _  ___  __ _____   ___  /  _/__  __| |__ ___ __
 / __ |/ _ \/ _ \/ _ \/ // /  ' \/ _ \/ // (_-<  / _ \_/ // _ \/ _  / // /\ \ /
/_/ |_/_//_/\___/_//_/\_, /_/_/_/\___/\_,_/___/ /_//_/___/_//_/\_,_/\_,_//_\_\
                     /___/          Anonymous Inbox Bot · by nauseatt
BANNER
}

# ----------------------------- prerequisites --------------------------------
need_git() {
  command -v git >/dev/null 2>&1 || die "git is required. Install it and re-run."
}

detect_compose() {
  if command -v docker >/dev/null 2>&1; then
    if docker compose version >/dev/null 2>&1; then
      echo "docker compose"; return 0
    elif command -v docker-compose >/dev/null 2>&1; then
      echo "docker-compose"; return 0
    fi
  fi
  echo ""; return 0
}

# ----------------------------- clone / update -------------------------------
fetch_repo() {
  if [ -d "${APP_DIR}/.git" ]; then
    info "Updating existing checkout in ${APP_DIR} ..."
    git -C "${APP_DIR}" fetch --quiet origin "${BRANCH}"
    git -C "${APP_DIR}" checkout --quiet "${BRANCH}"
    git -C "${APP_DIR}" pull --quiet --ff-only origin "${BRANCH}" || warn "Could not fast-forward; keeping local state."
  elif [ -f "main.py" ] && [ -d "bot" ]; then
    info "Running from inside the repository — skipping clone."
    APP_DIR="."
  else
    info "Cloning ${REPO_URL} (branch ${BRANCH}) ..."
    git clone --quiet --branch "${BRANCH}" "${REPO_URL}" "${APP_DIR}"
  fi
  ok "Source ready."
}

# ----------------------------- configuration --------------------------------
prompt_default() {
  # $1 = prompt, $2 = default, $3 = varname
  local prompt="$1" def="$2" __var="$3" ans
  if [ -n "$def" ]; then
    read -rp "$(printf '%s%s%s [%s]: ' "${BOLD}" "$prompt" "${RESET}" "$def")" ans
    ans="${ans:-$def}"
  else
    read -rp "$(printf '%s%s%s: ' "${BOLD}" "$prompt" "${RESET}")" ans
  fi
  printf -v "$__var" '%s' "$ans"
}

configure_env() {
  local env_path="${APP_DIR}/.env"
  if [ -f "$env_path" ]; then
    warn "A .env already exists at ${env_path}."
    read -rp "Overwrite it? [y/N]: " reconf
    case "${reconf:-N}" in
      y|Y) ;;
      *) ok "Keeping existing .env."; return 0 ;;
    esac
  fi

  echo
  info "Bot configuration — grab your token from ${DIM}@BotFather${RESET} and your ID from ${DIM}@userinfobot${RESET}."
  echo

  local BOT_TOKEN OWNER_ID BOT_USERNAME DEFAULT_LANG
  while :; do
    prompt_default "Telegram BOT_TOKEN" "" BOT_TOKEN
    [ -n "$BOT_TOKEN" ] && break
    warn "BOT_TOKEN cannot be empty."
  done
  while :; do
    prompt_default "Your Telegram OWNER_ID (numeric)" "" OWNER_ID
    [[ "$OWNER_ID" =~ ^[0-9]+$ ]] && break
    warn "OWNER_ID must be a number."
  done
  prompt_default "Bot username (without @)" "AnonInboxBot" BOT_USERNAME
  prompt_default "Default language (fa/en)" "fa" DEFAULT_LANG

  cp "${APP_DIR}/.env.example" "$env_path"
  # Portable in-place edits (Linux + macOS)
  _set() { local k="$1" v="$2"; local esc; esc=$(printf '%s' "$v" | sed -e 's/[\/&]/\\&/g'); sed -i.bak -E "s/^${k}=.*/${k}=${esc}/" "$env_path" && rm -f "${env_path}.bak"; }
  _set BOT_TOKEN "$BOT_TOKEN"
  _set OWNER_ID "$OWNER_ID"
  _set BOT_USERNAME "$BOT_USERNAME"
  _set DEFAULT_LANG "$DEFAULT_LANG"
  ok "Wrote ${env_path}"
}

# ----------------------------- deployment -----------------------------------
deploy_docker() {
  local compose="$1"
  info "Deploying with ${compose} ..."
  ( cd "${APP_DIR}" && ${compose} up -d --build )
  ok "Container is up. Follow logs with:"
  printf "   %scd %s && %s logs -f%s\n" "${DIM}" "${APP_DIR}" "${compose}" "${RESET}"
}

deploy_venv() {
  warn "Docker not found — falling back to a local Python virtualenv."
  command -v python3 >/dev/null 2>&1 || die "python3 is required for the venv fallback."
  ( cd "${APP_DIR}" \
    && python3 -m venv .venv \
    && . .venv/bin/activate \
    && pip install --quiet --upgrade pip \
    && pip install --quiet -r requirements.txt )
  ok "Dependencies installed."
  echo
  info "Start the bot with:"
  printf "   %scd %s && source .venv/bin/activate && python main.py%s\n" "${DIM}" "${APP_DIR}" "${RESET}"
}

# ------------------------------- main ---------------------------------------
main() {
  banner
  need_git
  fetch_repo
  configure_env

  local compose; compose="$(detect_compose)"
  echo
  if [ -n "$compose" ]; then
    deploy_docker "$compose"
  else
    deploy_venv
  fi

  echo
  ok "Anonymous Inbox Bot is ready. Open Telegram and send /start to your bot."
}

main "$@"
