# Author: nauseatt
"""Aggregate all routers in registration order."""

from aiogram import Router

from . import admin, anon_message, settings, start

_MODULE_ROUTERS = (start.router, admin.router, settings.router, anon_message.router)


def reset_routers() -> None:
    """Detach module-level routers from any parent.

    Useful for tests where we want to build a fresh dispatcher tree on every
    test case. Has no effect in production (the bot is built once at startup).
    """
    for router in _MODULE_ROUTERS:
        # Bypass the parent_router setter which intentionally rejects re-attaching.
        router._parent_router = None  # type: ignore[attr-defined]


def get_main_router() -> Router:
    reset_routers()
    root = Router(name="root")
    # Order matters! Admin & settings FSM states should be processed BEFORE
    # the generic "anon_message" catch-all that reacts to free-form messages.
    root.include_router(start.router)
    root.include_router(admin.router)
    root.include_router(settings.router)
    root.include_router(anon_message.router)
    return root
