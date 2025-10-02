"""
Decorators for the Telegram bot.
"""
import logging
from functools import wraps
from telegram import Update
from telegram.ext import ContextTypes
from config import ENVIRONMENT

logger = logging.getLogger(__name__)

try:
    import sentry_sdk
    SENTRY_AVAILABLE = True
except ImportError:
    SENTRY_AVAILABLE = False
    logger.warning("Sentry SDK not available")


def SentryUserContext(func):
    """Decorator to add user context to Sentry."""
    @wraps(func)
    async def wrapper(
        update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs
    ):
        # Skip Sentry in development mode or if not available
        if ENVIRONMENT == "development" or not SENTRY_AVAILABLE:
            return await func(update, context, *args, **kwargs)

        # Check if update is None to prevent AttributeError
        if update is not None:
            user = update.effective_user
            if user:
                sentry_sdk.set_user(
                    {
                        "id": user.id,
                        "username": user.username,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                    }
                )
            else:
                sentry_sdk.set_user(None)
        else:
            sentry_sdk.set_user(None)

        try:
            return await func(update, context, *args, **kwargs)
        except Exception as e:
            sentry_sdk.capture_exception(e)
            # Optionally re-raise the exception if you want it to be handled by other mechanisms as well
            # raise e

    return wrapper
