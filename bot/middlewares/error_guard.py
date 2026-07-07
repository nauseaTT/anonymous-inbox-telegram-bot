# Author: nauseatt
"""Catch-all error middleware for handler-level exceptions.

Goals:
- Never let an exception silently break the dispatcher loop.
- Log full traceback once, with the offending update/user context.
- Optionally notify the bot owner about unexpected errors so they don't pile
  up unnoticed in production.
"""

from __future__ import annotations

import logging
import traceback
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import TelegramObject

log = logging.getLogger(__name__)


class ErrorGuardMiddleware(BaseMiddleware):
    """Wrap every handler call in try/except so the dispatcher never dies."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        try:
            return await handler(event, data)
        except TelegramRetryAfter as e:
            # Flood control hit. aiogram already raises this, but if a handler
            # ignored it we surface it as a warning and back off.
            log.warning(
                "TelegramRetryAfter after %s seconds — caller should slow down", e.retry_after
            )
        except TelegramForbiddenError as e:
            # User blocked the bot, kicked it, etc. Not actionable — INFO log.
            log.info("Forbidden: %s", e)
        except TelegramBadRequest as e:
            # Most often: edit failed because nothing changed. Downgrade to WARNING.
            log.warning("Bad request: %s", e)
        except Exception as exc:
            user = data.get("event_from_user")
            user_id = getattr(user, "id", None)
            log.error(
                "Unhandled exception in handler (user_id=%s, event=%s):\n%s",
                user_id,
                type(event).__name__,
                "".join(traceback.format_exception(exc)),
            )
        return None
