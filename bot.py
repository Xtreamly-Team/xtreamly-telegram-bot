"""
Main Telegram bot application.

This bot provides a comprehensive interface for managing trading wallets and bots
through Telegram messaging.

Features:
- Wallet management (create, delete, view)
- Trading bot creation and management
- Account settings and profile management
- Real-time notifications and status updates

The bot is structured with:
- handlers/ - Command and callback handlers
- services/ - API clients and business logic
- utils/ - Utility functions and helpers
- decorators.py - Custom decorators for logging and error handling
"""

import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from config import BOT_TOKEN, ENVIRONMENT

# Import handlers
from handlers import *

# Import services and utilities
from services.api_client import api_client

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

# Get logger
logger = logging.getLogger(__name__)


def main() -> None:
    """Start the bot."""
    # Initialize Sentry only in production
    if ENVIRONMENT == "production":
        try:
            import sentry_sdk
            from config import SENTRY_DSN_TELEGRAM_BOT

            if SENTRY_DSN_TELEGRAM_BOT:
                sentry_sdk.init(
                    dsn=SENTRY_DSN_TELEGRAM_BOT,
                    environment=ENVIRONMENT,
                    traces_sample_rate=0.1,
                )
                logger.info("Sentry initialized for production")
            else:
                logger.warning("SENTRY_DSN_TELEGRAM_BOT not set for production")
        except ImportError:
            logger.warning("Sentry SDK not available")
    else:
        logger.info("Sentry disabled for development environment")

    # Create the Application and pass it your bot's token
    token = BOT_TOKEN

    application = Application.builder().token(token).build()

    # Add command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("dashboard", dashboard_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(CommandHandler("profile", profile_command))
    application.add_handler(CommandHandler("delete", delete_command))
    application.add_handler(CommandHandler("wallets", wallets_command))
    application.add_handler(CommandHandler("create_wallet", create_wallet_command))
    application.add_handler(CommandHandler("delete_wallet", delete_wallet_command))
    application.add_handler(CommandHandler("create_bot", create_bot_command))
    application.add_handler(CommandHandler("bots", bots_command))
    application.add_handler(CommandHandler("delete_bot", delete_bot_command))
    application.add_handler(CommandHandler("cancel", cancel_command))

    # Add callback query handlers
    application.add_handler(CallbackQueryHandler(start_callback, pattern="^start_"))
    application.add_handler(CallbackQueryHandler(profile_callback, pattern="^profile_"))
    application.add_handler(CallbackQueryHandler(consent_callback, pattern="^consent_"))
    application.add_handler(
        CallbackQueryHandler(
            delete_wallet_callback,
            pattern="^(del_w_|confirm_del_|delete_wallet_cancel)",
        )
    )
    # Note: delete_callback not implemented yet
    application.add_handler(
        CallbackQueryHandler(
            bot_callback,
            pattern="^(select_wallet_|create_bot_|del_bot_|confirm_del_bot_|delete_bot_|bot_name_|exchange_|token_|size_|leverage_|bot_exchange_|bot_leverage_|create_bot_final|init_bot_with_keys|activate_bot_|deactivate_bot_|delete_bot_|initialize_bot_|start_delete_account|confirm_delete_account|consent_|confirm_del_|delete_wallet_cancel|create_wallet|bot_name_custom)",
        )
    )

    # Fallback for any unmatched callback patterns
    async def fallback_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle unmatched callback queries"""
        query = update.callback_query
        await query.answer()
        await query.edit_message_text("❌ Unknown command. Please use /start to begin.")
    
    application.add_handler(CallbackQueryHandler(fallback_callback))

    # Add message handler for bot configuration

    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_input)
    )

    # Add error handler
    application.add_error_handler(error_handler)

    # Start the bot
    logger.info("Starting bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
