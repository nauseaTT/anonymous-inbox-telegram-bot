# Author: nauseatt
"""FSM states used across handlers."""

from aiogram.fsm.state import State, StatesGroup


class AnonFlow(StatesGroup):
    waiting_for_message  = State()   # user is writing an anonymous message to someone
    waiting_for_reply    = State()   # user is replying to an anon message they received


class SettingsFlow(StatesGroup):
    waiting_for_welcome  = State()


class AdminFlow(StatesGroup):
    waiting_broadcast    = State()
    waiting_ban_id       = State()
    waiting_ban_reason   = State()
    waiting_unban_id     = State()
    waiting_addadmin_id  = State()
    waiting_deladmin_id  = State()
    waiting_sponsor_id   = State()
    waiting_promo_text   = State()
    waiting_promo_url    = State()
