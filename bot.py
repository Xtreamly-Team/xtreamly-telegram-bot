import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from api_client import api_client
import sentry_sdk
from functools import wraps

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

# Get logger
logger = logging.getLogger(__name__)


def SentryUserContext(func):
    @wraps(func)
    async def wrapper(
        update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs
    ):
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

        try:
            return await func(update, context, *args, **kwargs)
        except Exception as e:
            sentry_sdk.capture_exception(e)
            # Optionally re-raise the exception if you want it to be handled by other mechanisms as well
            # raise e

    return wrapper


@SentryUserContext
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user

    # Check if user is already registered
    user_data = api_client.get_user(user.id)

    if user_data and not user_data.get("error"):
        # User is already registered - show main commands and account management
        keyboard = [
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            ],
            [
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
            [
                InlineKeyboardButton(
                    "👤 Account Settings", callback_data="start_manage_account"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        welcome_message = f"""👋 Welcome back, {user.first_name}!


<b>By using this bot, you have accepted our Terms and Conditions.</b>

<b>Quick Actions:</b>
• View your wallets and bots
• Create new wallets and trading bots
• Manage your account

<b>Main Commands:</b>
• /wallets - View all your wallets
• /create_wallet - Create a new wallet
• /bots - View all your bots
• /create_bot - Create a trading bot
• /help - See all available commands

Choose an action below or use the commands directly!"""

        await update.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )
    else:
        # User not registered - show original consent flow
        keyboard = [
            [
                InlineKeyboardButton("✅ I Accept", callback_data="consent_accept"),
                InlineKeyboardButton("❌ Decline", callback_data="consent_decline"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        # Welcome message with consent request
        welcome_message = f"""
Hi {user.first_name}! 👋

Welcome to the Xtreamly Telegram Bot!

To get started, we need your consent to sign you up for Xtreamly services. By accepting, you agree to our Terms and Conditions.

📋 **Terms and Conditions:** [Link will be provided later]

Please review our terms and click "I Accept" to continue, or "Decline" if you don't wish to proceed.
        """

        await update.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )


@SentryUserContext
async def consent_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle consent acceptance or rejection."""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "consent_accept":
        # User accepted consent - register with API
        user_data = {
            "telegram_id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "language_code": user.language_code,
            "is_bot": user.is_bot,
        }

        # Try to register user with API
        api_response = api_client.register_user(user_data)

        if api_response and not api_response.get("error"):
            # User successfully registered - show dashboard
            keyboard = [
                [
                    InlineKeyboardButton(
                        "💼 My Wallets", callback_data="start_wallets"
                    ),
                    InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
                ],
                [
                    InlineKeyboardButton(
                        "➕ Create Wallet", callback_data="start_create_wallet"
                    ),
                    InlineKeyboardButton(
                        "➕ Create Bot", callback_data="start_create_bot"
                    ),
                ],
                [
                    InlineKeyboardButton(
                        "👤 Manage Account", callback_data="start_manage_account"
                    ),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            welcome_message = f"""🎉 Great! {user.first_name}, you've successfully signed up for Xtreamly!

<b>By using this bot, you have accepted our Terms and Conditions.</b>

<b>Quick Actions:</b>
• View your wallets and bots
• Create new wallets and trading bots
• Manage your account

<b>Main Commands:</b>
• /wallets - View all your wallets
• /create_wallet - Create a new wallet
• /bots - View all your bots
• /create_bot - Create a trading bot
• /help - See all available commands

Choose an action below or use the commands directly!"""

            await query.edit_message_text(
                welcome_message, reply_markup=reply_markup, parse_mode="HTML"
            )
            logger.info(
                f"User {user.id} ({user.username}) accepted consent and registered with API"
            )
        elif (
            api_response
            and api_response.get("error")
            and api_response.get("status_code") == 400
        ):
            # User already exists
            await query.edit_message_text(
                f"👋 Welcome back, {user.first_name}!\n\n"
                "You're already signed up for Xtreamly! 🎉\n\n"
                "<b>By using this bot, you have accepted our Terms and Conditions.</b>\n\n"
                "You can use all the bot features. Type /help to see available commands.",
                parse_mode="HTML",
            )
            logger.info(
                f"User {user.id} ({user.username}) already exists, showing welcome back message"
            )
        else:
            # API error or connection issue - offer to delete if user was created
            await query.edit_message_text(
                f"⚠️ Sorry, {user.first_name}!\n\n"
                "There was an issue connecting to our servers during registration.\n\n"
                "If you were partially registered, you can use /delete to remove your account and try again.\n\n"
                "Otherwise, please try again later or contact support.",
                parse_mode="HTML",
            )
            logger.warning(
                f"User {user.id} ({user.username}) accepted consent but API registration failed"
            )

    elif query.data == "consent_decline":
        # User declined consent - check if they exist and remove them
        user_exists = api_client.get_user(user.id)

        if user_exists and not user_exists.get("error"):
            # User exists, remove them
            delete_response = api_client.delete_user_by_telegram_id(user.id)
            if delete_response and not delete_response.get("error"):
                await query.edit_message_text(
                    f"😔 No problem, {user.first_name}!\n\n"
                    "Your account has been removed as requested.\n\n"
                    "If you change your mind, just type /start again to review our terms and sign up.\n\n"
                    "Thank you for your interest in Xtreamly!",
                    parse_mode="HTML",
                )
                logger.info(
                    f"User {user.id} ({user.username}) declined consent and was removed from database"
                )
            else:
                await query.edit_message_text(
                    f"😔 No problem, {user.first_name}!\n\n"
                    "If you change your mind, just type /start again to review our terms and sign up.\n\n"
                    "Thank you for your interest in Xtreamly!",
                    parse_mode="HTML",
                )
                logger.warning(
                    f"User {user.id} ({user.username}) declined consent but couldn't be removed from database"
                )
        else:
            # User doesn't exist, just show decline message
            await query.edit_message_text(
                f"😔 No problem, {user.first_name}!\n\n"
                "If you change your mind, just type /start again to review our terms and sign up.\n\n"
                "Thank you for your interest in Xtreamly!",
                parse_mode="HTML",
            )
            logger.info(f"User {user.id} ({user.username}) declined consent")


@SentryUserContext
async def start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle start button callbacks for registered users."""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "start_wallets":
        # Create a simple update object that works
        class SimpleUpdate:
            def __init__(self, user, message):
                self.effective_user = user
                self.message = message

        fake_update = SimpleUpdate(user, query.message)
        await wallets_command(fake_update, context)

    elif query.data == "start_bots":
        # Create a simple update object that works
        class SimpleUpdate:
            def __init__(self, user, message):
                self.effective_user = user
                self.message = message

        fake_update = SimpleUpdate(user, query.message)
        await bots_command(fake_update, context)

    elif query.data == "start_create_wallet":
        # Create a simple update object that works
        class SimpleUpdate:
            def __init__(self, user, message):
                self.effective_user = user
                self.message = message

        fake_update = SimpleUpdate(user, query.message)
        await create_wallet_command(fake_update, context)

    elif query.data == "start_create_bot":
        # Create a simple update object that works
        class SimpleUpdate:
            def __init__(self, user, message):
                self.effective_user = user
                self.message = message

        fake_update = SimpleUpdate(user, query.message)
        await create_bot_command(fake_update, context)

    elif query.data == "start_delete_bot":
        # Create a simple update object that works
        class SimpleUpdate:
            def __init__(self, user, message):
                self.effective_user = user
                self.message = message

        fake_update = SimpleUpdate(user, query.message)
        await delete_bot_command(fake_update, context)

    elif query.data == "start_over":
        # Show the main start dashboard
        keyboard = [
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            ],
            [
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
            [
                InlineKeyboardButton(
                    "👤 Account Settings", callback_data="start_manage_account"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        welcome_message = f"""👋 Welcome back, {user.first_name}!

🎉 You're already signed up for Xtreamly!

<b>By using this bot, you have accepted our Terms and Conditions.</b>

<b>Quick Actions:</b>
• View your wallets and bots
• Create new wallets and trading bots
• Manage your account

<b>Main Commands:</b>
• /wallets - View all your wallets
• /create_wallet - Create a new wallet
• /bots - View all your bots
• /create_bot - Create a trading bot
• /help - See all available commands

Choose an action below or use the commands directly!"""

        await query.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )

    elif query.data == "start_manage_account":
        # Get user data to show profile information
        user_data = api_client.get_user(user.id)

        if user_data and not user_data.get("error"):
            # Get user's wallet and bot counts
            user_id = user_data.get("user_id")
            wallets_response = (
                api_client.get_user_wallets(str(user_id)) if user_id else None
            )
            bots_response = api_client.get_user_bots(str(user_id)) if user_id else None

            wallet_count = 0
            bot_count = 0

            if wallets_response and not wallets_response.get("error"):
                wallet_count = wallets_response.get("total", 0)

            if bots_response and isinstance(bots_response, list):
                bot_count = len(bots_response)
            elif (
                bots_response
                and isinstance(bots_response, dict)
                and not bots_response.get("error")
            ):
                bot_count = len(bots_response) if isinstance(bots_response, list) else 0

            # Create account management keyboard
            keyboard = [
                [
                    InlineKeyboardButton(
                        "📊 View Profile", callback_data="profile_view"
                    ),
                    InlineKeyboardButton(
                        "❌ Delete Account", callback_data="profile_delete"
                    ),
                ],
                [
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                    InlineKeyboardButton(
                        "💼 My Wallets", callback_data="start_wallets"
                    ),
                ],
                [
                    InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
                    InlineKeyboardButton(
                        "➕ Create Bot", callback_data="start_create_bot"
                    ),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.message.reply_text(
                f"👤 <b>Account Management</b>\n\n"
                f"<b>Profile Information:</b>\n"
                f"• Name: {user.first_name} {user.last_name or ''}\n"
                f"• Username: @{user.username or 'Not set'}\n"
                f"• User ID: {user.id}\n"
                f"• Account Status: ✅ Active\n\n"
                f"<b>Your Activity:</b>\n"
                f"• Wallets: {wallet_count}\n"
                f"• Trading Bots: {bot_count}\n\n"
                f"<b>Account Actions:</b>\n"
                f"• View detailed profile information\n"
                f"• Delete your account (permanent)\n\n"
                f"Choose an action below:",
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
        else:
            await query.message.reply_text(
                f"❌ Unable to load account information. Please try again later.",
                parse_mode="HTML",
            )


@SentryUserContext
async def profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle profile management callbacks."""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "profile_view":
        # Show detailed profile information
        user_data = api_client.get_user(user.id)

        if user_data and not user_data.get("error"):
            # Get additional user details
            user_id = user_data.get("user_id")
            created_at = user_data.get("created_at", "Unknown")
            enabled = user_data.get("enabled", False)
            subscribed = user_data.get("subscribed", False)

            # Get wallet and bot counts
            wallets_response = (
                api_client.get_user_wallets(str(user_id)) if user_id else None
            )
            bots_response = api_client.get_user_bots(str(user_id)) if user_id else None

            wallet_count = 0
            bot_count = 0

            if wallets_response and not wallets_response.get("error"):
                wallet_count = wallets_response.get("total", 0)

            if bots_response and isinstance(bots_response, list):
                bot_count = len(bots_response)
            elif (
                bots_response
                and isinstance(bots_response, dict)
                and not bots_response.get("error")
            ):
                bot_count = len(bots_response) if isinstance(bots_response, list) else 0

            keyboard = [
                [
                    InlineKeyboardButton(
                        "🔙 Account Management",
                        callback_data="start_manage_account",
                    ),
                    InlineKeyboardButton(
                        "🏠 Main Menu",
                        callback_data="start_over",
                    ),
                ],
                [
                    InlineKeyboardButton(
                        "💼 My Wallets",
                        callback_data="start_wallets",
                    ),
                    InlineKeyboardButton(
                        "🤖 My Bots",
                        callback_data="start_bots",
                    ),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.message.reply_text(
                f"📊 <b>Detailed Profile Information</b>\n\n"
                f"<b>Personal Information:</b>\n"
                f"• First Name: {user.first_name}\n"
                f"• Last Name: {user.last_name or 'Not provided'}\n"
                f"• Username: @{user.username or 'Not set'}\n"
                f"• Telegram ID: {user.id}\n"
                f"• Language: {user.language_code or 'Not set'}\n\n"
                f"<b>Account Details:</b>\n"
                f"• User ID: {user_id}\n"
                f"• Account Status: {'✅ Active' if enabled else '❌ Inactive'}\n"
                f"• Subscription: {'✅ Subscribed' if subscribed else '❌ Not subscribed'}\n"
                f"• Created: {created_at}\n\n"
                f"<b>Activity Summary:</b>\n"
                f"• Total Wallets: {wallet_count}\n"
                f"• Total Trading Bots: {bot_count}\n\n"
                f"<b>Terms and Conditions:</b>\n"
                f"• By using this bot, you have accepted our Terms and Conditions\n"
                f"• Your data is handled according to our Privacy Policy",
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
        else:
            await query.message.reply_text(
                f"❌ Unable to load profile information. Please try again later.",
                parse_mode="HTML",
            )

    elif query.data == "profile_delete":
        # Show delete account confirmation
        keyboard = [
            [
                InlineKeyboardButton(
                    "✅ Yes, Delete My Account", callback_data="delete_confirm"
                ),
                InlineKeyboardButton("❌ Cancel", callback_data="delete_cancel"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text(
            f"⚠️ <b>Delete Account Confirmation</b>\n\n"
            f"{user.first_name}, are you sure you want to delete your account?\n\n"
            f"<b>This will permanently remove:</b>\n"
            f"• Your user profile and account\n"
            f"• All your wallets and wallet data\n"
            f"• All your trading bots and bot configurations\n"
            f"• All trading history and bot activity\n"
            f"• All associated data and settings\n\n"
            f"<b>⚠️ WARNING: This action cannot be undone!</b>\n\n"
            f"All your wallets will be deleted and any active trading bots will be stopped immediately.\n\n"
            f"Click 'Yes, Delete My Account' to confirm or 'Cancel' to keep your account.",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )

    elif query.data == "profile_back":
        # Go back to main start menu
        keyboard = [
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            ],
            [
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
            [
                InlineKeyboardButton(
                    "👤 Account Settings", callback_data="start_manage_account"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        welcome_message = f"""👋 Welcome back, {user.first_name}!

🎉 You're already signed up for Xtreamly!

<b>By using this bot, you have accepted our Terms and Conditions.</b>

<b>Quick Actions:</b>
• View your wallets and bots
• Create new wallets and trading bots
• Manage your account

<b>Main Commands:</b>
• /wallets - View all your wallets
• /create_wallet - Create a new wallet
• /bots - View all your bots
• /create_bot - Create a trading bot
• /help - See all available commands

Choose an action below or use the commands directly!"""

        await query.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )


@SentryUserContext
async def delete_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle delete confirmation callback."""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "delete_confirm":
        # User confirmed deletion - show processing message
        await query.edit_message_text(
            f"🗑️ <b>Deleting Account...</b>\n\n"
            f"{user.first_name}, we're removing all your data from our systems.\n\n"
            f"Please wait while we:\n"
            f"• Stop all active trading bots\n"
            f"• Delete all your wallets\n"
            f"• Remove your account and data\n\n"
            f"This may take a few moments...",
            parse_mode="HTML",
        )

        # Get user data first to delete wallets and bots
        user_data = api_client.get_user(user.id)
        deleted_wallets = 0
        deleted_bots = 0

        if user_data and not user_data.get("error"):
            user_id = user_data.get("user_id")

            # Delete all user's bots first
            if user_id:
                bots_response = api_client.get_user_bots(str(user_id))
                if bots_response and isinstance(bots_response, list):
                    for bot in bots_response:
                        bot_id = bot.get("bot_id")
                        if bot_id:
                            bot_delete_response = api_client.delete_bot(bot_id)
                            if bot_delete_response and not bot_delete_response.get(
                                "error"
                            ):
                                deleted_bots += 1
                                logger.info(f"Deleted bot {bot_id} for user {user.id}")

                # Delete all user's wallets
                wallets_response = api_client.get_user_wallets(str(user_id))
                if wallets_response and not wallets_response.get("error"):
                    wallets = wallets_response.get("wallets", [])
                    for wallet in wallets:
                        wallet_id = wallet.get("wallet_id")
                        if wallet_id:
                            wallet_delete_response = api_client.delete_wallet(
                                str(wallet_id)
                            )
                            if (
                                wallet_delete_response
                                and not wallet_delete_response.get("error")
                            ):
                                deleted_wallets += 1
                                logger.info(
                                    f"Deleted wallet {wallet_id} for user {user.id}"
                                )

        # Now delete the user account
        delete_response = api_client.delete_user_by_telegram_id(user.id)

        if delete_response and not delete_response.get("error"):
            await query.edit_message_text(
                f"✅ <b>Account Successfully Deleted</b>\n\n"
                f"🗑️ {user.first_name}, your account has been completely removed!\n\n"
                f"<b>What was deleted:</b>\n"
                f"• Your user account and profile\n"
                f"• {deleted_wallets} wallet(s) and all wallet data\n"
                f"• {deleted_bots} trading bot(s) and all bot configurations\n"
                f"• All trading history and activity data\n"
                f"• All associated settings and preferences\n\n"
                f"<b>All data has been permanently removed from our systems.</b>\n\n"
                f"If you change your mind, you can always use /start to create a new account.\n\n"
                f"Thank you for using Xtreamly!",
                parse_mode="HTML",
            )
            logger.info(
                f"User {user.id} ({user.username}) confirmed account deletion - deleted {deleted_wallets} wallets and {deleted_bots} bots"
            )
        else:
            await query.edit_message_text(
                f"❌ <b>Deletion Failed</b>\n\n"
                f"Sorry, {user.first_name}!\n\n"
                f"There was an error deleting your account. Please try again later or contact support.\n\n"
                f"<b>Your account is still active.</b>\n\n"
                f"If the problem persists, please contact our support team.",
                parse_mode="HTML",
            )
            logger.error(f"Failed to delete user {user.id} ({user.username}) account")

    elif query.data == "delete_cancel":
        # User cancelled deletion
        await query.edit_message_text(
            f"✅ {user.first_name}, account deletion cancelled.\n\n"
            "Your account remains active. Use /help to see available commands.",
            parse_mode="HTML",
        )
        logger.info(f"User {user.id} ({user.username}) cancelled account deletion")


@SentryUserContext
async def delete_wallet_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle wallet deletion callback."""
    try:
        query = update.callback_query
        await query.answer()

        user = query.from_user
        logger.info(
            f"Delete wallet callback received: {query.data} from user {user.id} ({user.username})"
        )

        if query.data == "delete_wallet_cancel":
            # User cancelled wallet deletion
            await query.edit_message_text(
                f"✅ {user.first_name}, wallet deletion cancelled.\n\n"
                "Your wallets remain safe. Use /wallets to view them.",
                parse_mode="HTML",
            )
            logger.info(f"User {user.id} ({user.username}) cancelled wallet deletion")
            return

        # Extract wallet_id from callback data using mapping
        if query.data.startswith("del_w_"):
            wallet_mapping = context.user_data.get("wallet_mapping", {})
            logger.info(f"Wallet mapping {wallet_mapping}")
            wallet_id = wallet_mapping.get(query.data)

            wallet_to_be_deleted = api_client.get_wallet_by_id(wallet_id)
            logger.info(f"Wallet to be deleted (if confirmed) {wallet_to_be_deleted}")

            if (not wallet_id) or (not wallet_to_be_deleted):
                await query.edit_message_text(
                    f"❌ {user.first_name}, wallet selection expired. Please use /delete_wallet again.",
                    parse_mode="HTML",
                )
                logger.error(
                    f"Wallet mapping not found for callback data: {query.data}"
                )
                return

            wallet_public_key = wallet_to_be_deleted["public_key"]
            user_id = wallet_to_be_deleted["user_id"]
            user_wallet_keys = api_client.get_user_keys(user_id)
            logger.info(f"Wallet Keys: {user_wallet_keys}")
            wallet_private_key = ""

            for wallet in user_wallet_keys.get("wallets", []):
                if wallet.get("wallet_id") == wallet_id:
                    wallet_private_key = wallet.get("private_key")

            if not wallet_private_key:
                await query.edit_message_text(
                    f"❌ Error in getting private key",
                    parse_mode="HTML",
                )
                logger.error(
                    f"Wallet mapping not found for callback data: {query.data}"
                )
                return

            # api_client.g
            # Show confirmation dialog
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🗑️ Yes, Delete Wallet",
                        callback_data=f"confirm_del_{query.data}",
                    ),
                    InlineKeyboardButton(
                        "❌ Cancel", callback_data="delete_wallet_cancel"
                    ),
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            # Show only first 8 chars of wallet_id for display
            display_id = (
                f"{str(wallet_id)[:8]}..."
                if len(str(wallet_id)) > 8
                else str(wallet_id)
            )

            await query.edit_message_text(
                f"⚠️ <b>Confirm Wallet Deletion</b>\n\n"
                f"{user.first_name}, are you absolutely sure you want to delete this wallet?\n\n"
                f"🔑 <b>Wallet ID:</b> <code>{display_id}</code>\n\n"
                f"🔑 <b>Wallet Address:</b> <code>{wallet_public_key}</code>\n\n"
                f"🔑 <b>Wallet Private Key:</b> <code>{wallet_private_key}</code>\n\n"
                f"⚠️ <b>This action cannot be undone!</b>\n"
                f"All data associated with this wallet will be permanently removed.\n"
                f"MAKE SURE TO BACK UP YOUR PRIVATE KEY BEFORE DELETING!!!!\n\n",
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
            logger.info(
                f"User {user.id} ({user.username}) requested deletion confirmation for wallet {display_id}"
            )
            return

        # Handle confirmed deletion
        if query.data.startswith("confirm_del_"):
            wallet_mapping = context.user_data.get("wallet_mapping", {})
            original_callback = query.data.replace("confirm_del_", "")
            wallet_id = wallet_mapping.get(original_callback)

            if not wallet_id:
                await query.edit_message_text(
                    f"❌ {user.first_name}, wallet selection expired. Please use /delete_wallet again.",
                    parse_mode="HTML",
                )
                logger.error(
                    f"Wallet mapping not found for confirmation callback: {query.data}"
                )
                return

            # Get wallet info for display
            display_id = (
                f"{str(wallet_id)[:8]}..."
                if len(str(wallet_id)) > 8
                else str(wallet_id)
            )

            # Delete wallet via API
            logger.info(
                f"Attempting to delete wallet with wallet_id: {wallet_id} (type: {type(wallet_id)}, length: {len(str(wallet_id))})"
            )
            delete_response = api_client.delete_wallet(str(wallet_id))

            if delete_response and not delete_response.get("error"):
                await query.edit_message_text(
                    f"✅ <b>Wallet Deleted Successfully!</b>\n\n"
                    f"{user.first_name}, your wallet has been permanently deleted:\n\n"
                    f"🔑 <b>Wallet ID:</b> <code>{display_id}</code>\n\n"
                    f"All associated data has been removed from our systems.\n\n"
                    f"Use /wallets to view your remaining wallets or /create_wallet to create a new one.",
                    parse_mode="HTML",
                )
                logger.info(
                    f"User {user.id} ({user.username}) successfully deleted wallet {display_id}"
                )
            else:
                error_detail = (
                    delete_response.get("detail", "Unknown error")
                    if delete_response
                    else "No response from server"
                )
                await query.edit_message_text(
                    f"❌ <b>Wallet Deletion Failed</b>\n\n"
                    f"{user.first_name}, there was an error deleting your wallet:\n\n"
                    f"🔑 <b>Wallet ID:</b> <code>{display_id}</code>\n"
                    f"❌ <b>Error:</b> {error_detail}\n\n"
                    f"Please try again later or contact support if the problem persists.",
                    parse_mode="HTML",
                )
                logger.error(
                    f"Failed to delete wallet {display_id} for user {user.id} ({user.username}): {error_detail}"
                )

    except Exception as e:
        logger.error(f"Error in delete_wallet_callback: {e}")
        try:
            await query.edit_message_text(
                f"❌ {user.first_name}, there was an unexpected error processing your request.\n\n"
                "Please try again later or contact support.",
                parse_mode="HTML",
            )
        except Exception:
            pass  # If we can't even send an error message, just log it


@SentryUserContext
async def wallets_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View all user wallets."""
    user = update.effective_user

    # Get user data first
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to be registered first.\n\n"
            "Use /start to create an account.",
            parse_mode="HTML",
        )
        return

    user_id = user_data.get("user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID.\n\n"
            "Please try again later or contact support.",
            parse_mode="HTML",
        )
        return

    # Get user wallets
    wallets_response = api_client.get_user_wallets(str(user_id))
    logger.info(f"Get user wallets API response: {wallets_response}")
    if not wallets_response or wallets_response.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to fetch your wallets.\n\n"
            "Please try again later or contact support.",
            parse_mode="HTML",
        )
        return

    wallets = wallets_response.get("wallets", [])
    total = wallets_response.get("total", 0)

    if total == 0:
        wallets_text = f"""💼 <b>Your Wallets</b>

{user.first_name}, you don't have any wallets yet.

Use /create_wallet to create your first wallet!"""

        # Create inline keyboard with start over option for empty wallets
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
            ],
            [
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            wallets_text, reply_markup=reply_markup, parse_mode="HTML"
        )
        return
    else:
        wallets_text = f"""💼 <b>Your Wallets</b> ({total} total)

"""
        for i, wallet in enumerate(wallets, 1):
            logger.info(f"{i}- Wallet Directory: {wallet}")
            created_at = wallet.get("created_at", "Unknown")
            # Ensure created_at doesn't contain HTML or special characters
            if isinstance(created_at, str):
                created_at = created_at.replace("<", "&lt;").replace(">", "&gt;")

            wallet_id = wallet.get("wallet_id", "Unknown")
            wallet_name = wallet.get("name", f"Wallet {i}")
            wallet_public_key = wallet.get("public_key")
            # Show only first 8 chars of wallet_id for display
            display_id = (
                f"{str(wallet_id)[:8]}..."
                if len(str(wallet_id)) > 8
                else str(wallet_id)
            )

            # Check bot assignment status
            is_assigned = wallet.get("is_assigned", False)
            bot_name = wallet.get("bot_name", "")
            bot_exchange = wallet.get("bot_exchange", "")

            status_icon = "🔗" if is_assigned else "🔓"
            status_text = (
                f"Assigned to {bot_name} ({bot_exchange})"
                if is_assigned
                else "Available"
            )

            wallets_text += f"""<b>{i}. {wallet_name}</b> {status_icon}
   🆔 Address: <code>{wallet_public_key}</code>
   📊 Status: {status_text}
   📅 Created: {created_at}

"""

        wallets_text += """<b>Wallet Management:</b>
• Use /create_wallet to create a new wallet
• Use /delete_wallet to remove a wallet

<b>Bot Management:</b>
• Use /create_bot to create a trading bot
• Use /bots to view all your bots"""

        # Create inline keyboard with start over option
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
            ],
            [
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            wallets_text, reply_markup=reply_markup, parse_mode="HTML"
        )


@SentryUserContext
async def create_wallet_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Create a new wallet for the user."""
    user = update.effective_user

    # Get user data first
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to be registered first.\n\n"
            "Use /start to create an account.",
            parse_mode="HTML",
        )
        return

    user_id = user_data.get("user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID.\n\n"
            "Please try again later or contact support.",
            parse_mode="HTML",
        )
        return

    # Store user_id in context for the conversation
    context.user_data["wallet_creation_user_id"] = user_id

    # Create navigation keyboard
    keyboard = [
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
        ],
        [
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Ask for wallet name
    await update.message.reply_text(
        f"💼 <b>Create New Wallet</b>\n\n"
        f"{user.first_name}, let's create a new wallet for you!\n\n"
        f"Please enter a name for your wallet (e.g., 'Main Wallet', 'Trading Wallet', 'Savings'):\n\n"
        f"<i>Or send /cancel to cancel wallet creation.</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )

    # Set conversation state
    context.user_data["conversation_state"] = "waiting_for_wallet_name"
    return


@SentryUserContext
async def handle_wallet_name_input(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle wallet name input during wallet creation"""
    user = update.effective_user
    wallet_name = update.message.text.strip()

    logger.info(f"Processing wallet name input: '{wallet_name}' from user {user.id}")

    # Validate wallet name
    if len(wallet_name) > 100:
        await update.message.reply_text(
            f"❌ Wallet name is too long! Please keep it under 100 characters.\n\n"
            f"Please enter a shorter name:",
            parse_mode="HTML",
        )
        return

    if len(wallet_name) < 1:
        await update.message.reply_text(
            f"❌ Please enter a valid wallet name:\n\n"
            f"<i>Or send /cancel to cancel wallet creation.</i>",
            parse_mode="HTML",
        )
        return

    # Check for cancel command
    if wallet_name.lower() in ["/cancel", "cancel", "c"]:
        await update.message.reply_text(
            f"❌ Wallet creation cancelled.", parse_mode="HTML"
        )
        context.user_data.clear()
        return

    # Get user_id from context
    user_id = context.user_data.get("wallet_creation_user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ Session expired. Please use /create_wallet to start again.",
            parse_mode="HTML",
        )
        context.user_data.clear()
        return

    # Create wallet data with name
    wallet_data = {
        "user_id": user_id,
        "name": wallet_name,
        "meta_data": {"created_via": "telegram_bot", "telegram_user_id": user.id},
    }

    # Create wallet via API
    wallet_response = api_client.create_wallet(wallet_data)
    logger.info(f"Create wallet API response: {wallet_response}")
    logger.info(wallet_response)

    if not wallet_response or wallet_response.get("error"):
        error_detail = (
            wallet_response.get("detail", "Unknown error")
            if wallet_response
            else "No response"
        )

        # Handle specific error cases
        if "Wallet limit exceeded" in str(error_detail):
            await update.message.reply_text(
                f"❌ <b>Wallet Limit Exceeded</b>\n\n"
                f"{user.first_name}, you've reached the maximum number of wallets allowed.\n\n"
                f"Please delete an existing wallet first using /delete_wallet.",
                parse_mode="HTML",
            )
        else:
            await update.message.reply_text(
                f"❌ <b>Wallet Creation Failed</b>\n\n"
                f"{user.first_name}, unable to create your wallet.\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again with /create_wallet.",
                parse_mode="HTML",
            )

        # Clear conversation state
        context.user_data.clear()
        return

    # Success message
    created_wallet = wallet_response
    wallet_id = created_wallet.get("wallet_id", "Unknown")
    public_key = created_wallet.get("public_key")
    private_key = created_wallet.get("private_key")

    success_text = f"""✅ <b>Wallet Created Successfully!</b>

💼 <b>Name:</b> {wallet_name}
🆔 <b>Wallet ID:</b> <code>{str(wallet_id)[:8]}...</code>
🆔 <b>Wallet Address:</b> <code>{str(public_key)}</code>
🆔 <b>Wallet Private Key:</b> <code>{str(private_key)}</code>

{user.first_name}, your new wallet has been created and is ready to use!

⚠️ <b>Important:</b> Your wallet is securely stored. Never share your private keys with anyone!. You won't be able to see it later

Use /wallets to view all your wallets."""

    await update.message.reply_text(success_text, parse_mode="HTML")
    logger.info(
        f"User {user.id} ({user.username}) successfully created wallet '{wallet_name}' with ID {wallet_id}"
    )

    # Clear conversation state
    context.user_data.clear()
    logger.info(f"User {user.id} ({user.username}) created wallet {wallet_id}")


@SentryUserContext
async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Cancel any ongoing operation"""
    user = update.effective_user
    conversation_state = context.user_data.get("conversation_state")

    if conversation_state == "waiting_for_wallet_name":
        await update.message.reply_text(
            f"❌ Wallet creation cancelled.", parse_mode="HTML"
        )
    elif context.user_data.get("bot_config_step") or context.user_data.get(
        "bot_config"
    ):
        await update.message.reply_text(
            f"❌ Bot creation cancelled.", parse_mode="HTML"
        )
        # Clear bot configuration data
        context.user_data.pop("bot_config", None)
        context.user_data.pop("bot_config_step", None)
        context.user_data.pop("selected_wallet", None)
    else:
        await update.message.reply_text(
            f"ℹ️ No active operation to cancel.", parse_mode="HTML"
        )
        # Only clear all conversation state if no specific operation was cancelled
    context.user_data.clear()


@SentryUserContext
async def delete_wallet_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Delete a wallet."""
    user = update.effective_user

    # Get user data first
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to be registered first.\n\n"
            "Use /start to create an account.",
            parse_mode="HTML",
        )
        return

    user_id = user_data.get("user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID.\n\n"
            "Please try again later or contact support.",
            parse_mode="HTML",
        )
        return

    # Get user wallets to show options
    wallets_response = api_client.get_user_wallets(str(user_id))
    # logger.info(f"Wallet Response, {wallets_response}")
    if not wallets_response or wallets_response.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to fetch your wallets.\n\n"
            "Please try again later or contact support.",
            parse_mode="HTML",
        )
        return

    wallets = wallets_response.get("wallets", [])
    if not wallets:
        await update.message.reply_text(
            f"💼 {user.first_name}, you don't have any wallets to delete.\n\n"
            "Use /create_wallet to create a wallet first.",
            parse_mode="HTML",
        )
        return

    # Create inline keyboard with wallet options
    keyboard = []
    wallets_text = f"""🗑️ <b>Delete Wallet</b>

{user.first_name}, select the wallet you want to delete:

"""

    # Store wallet mapping in context for shorter callback data
    wallet_mapping = {}

    for i, wallet in enumerate(wallets, 1):
        created_at = wallet.get("created_at", "Unknown")
        wallet_id = wallet.get("wallet_id")
        wallet_name = wallet.get("name", f"Wallet {i}")
        wallet_publickey = wallet.get("public_key")
        if not wallet_id:
            logger.error(f"Wallet {i} missing wallet_id: {wallet}")
            continue

        wallets_text += f"<b>{i}.</b> {wallet_name}\n Address: {wallet_publickey}\n   📅 Created: {created_at}\n\n"

        # Use short callback data with index (max 64 chars: "del_w_123" = 9 chars)
        callback_data = f"del_w_{i}"
        logger.info(
            f"Wallet {i} - wallet_id: {wallet_id} - public_key: {wallet_publickey} (type: {type(wallet_id)}, length: {len(str(wallet_id))})"
        )
        wallet_mapping[callback_data] = wallet_id
        keyboard.append(
            [InlineKeyboardButton(f"🗑️ Delete Wallet {i}", callback_data=callback_data)]
        )
        logger.info(
            f"Created delete button for wallet {i} with callback_data: {callback_data} (length: {len(callback_data)})"
        )

    # Store mapping and wallets in context for later use
    context.user_data["wallet_mapping"] = wallet_mapping
    context.user_data["current_wallets"] = wallets

    # Add cancel button
    keyboard.append(
        [InlineKeyboardButton("❌ Cancel", callback_data="delete_wallet_cancel")]
    )

    reply_markup = InlineKeyboardMarkup(keyboard)
    wallets_text += "⚠️ <b>Warning:</b> Wallet deletion cannot be undone!"

    logger.info(f"Created keyboard with {len(keyboard)} buttons for user {user.id}")
    await update.message.reply_text(
        wallets_text, parse_mode="HTML", reply_markup=reply_markup
    )


@SentryUserContext
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    help_text = """🤖 <b>Available Commands:</b>

/start - Start the bot, review terms and conditions, and sign up for Xtreamly
/help - Show this help message
/status - Check API connectivity and bot status
/profile - View your user profile
/delete - Delete your account (with confirmation)

<b>Wallet Management:</b>
/wallets - View all your wallets
/create_wallet - Create a new wallet
/delete_wallet - Delete a wallet

<b>Bot Management:</b>
/create_bot - Create a new trading bot
/bots - View all your bots
/delete_bot - Delete a bot (releases wallet)

<b>Getting Started:</b>
1. Use /start to begin the signup process
2. Review our Terms and Conditions
3. Accept to continue or decline to exit

<b>Account Management:</b>
- Use /profile to view your account details
- Use /delete to remove your account if needed
- If you get errors during signup, use /delete to clean up and try again

This is the Xtreamly Telegram Bot created with python-telegram-bot."""

    # Create inline keyboard with start over option
    keyboard = [
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
        ],
        [
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            InlineKeyboardButton(
                "👤 Account Settings", callback_data="start_manage_account"
            ),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        help_text, reply_markup=reply_markup, parse_mode="HTML"
    )


@SentryUserContext
async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Check API connectivity and bot status."""
    # Check API health
    api_healthy = api_client.health_check()

    if api_healthy:
        status_text = f"""🟢 <b>Bot Status: Online</b>

✅ API Connection: Connected
🌐 Environment: {api_client.session.headers.get("User-Agent", "Unknown")}
🔗 API URL: {api_client.base_url}

Everything is working perfectly! 🎉"""
    else:
        status_text = f"""🟡 <b>Bot Status: Limited</b>

❌ API Connection: Disconnected
🌐 Environment: {api_client.session.headers.get("User-Agent", "Unknown")}
🔗 API URL: {api_client.base_url}

The bot is running but cannot connect to the API server. Some features may be limited."""

    await update.message.reply_text(status_text, parse_mode="HTML")


@SentryUserContext
async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View user profile from API."""
    user = update.effective_user

    # Try to get user data from API
    user_data = api_client.get_user(user.id)

    if user_data and not user_data.get("error"):
        profile_text = f"""👤 <b>Your Profile</b>

🆔 User ID: <code>{user_data.get("user_id", "N/A")}</code>
📱 Telegram ID: <code>{user.id}</code>
👤 Username: @{user.username or "Not set"}
📛 Name: {user.first_name} {user.last_name or ""}
🌐 Language: {user.language_code or "Not set"}
🤖 Bot: {"Yes" if user.is_bot else "No"}
✅ Status: {"Enabled" if user_data.get("enabled") else "Disabled"}
📅 Created: {user_data.get("created_at", "Unknown")}"""
    else:
        profile_text = f"""👤 <b>Your Profile (Local)</b>

🆔 Telegram ID: <code>{user.id}</code>
👤 Username: @{user.username or "Not set"}
📛 Name: {user.first_name} {user.last_name or ""}
🌐 Language: {user.language_code or "Not set"}
🤖 Bot: {"Yes" if user.is_bot else "No"}

⚠️ <b>Note:</b> Cannot fetch data from API server"""

    await update.message.reply_text(profile_text, parse_mode="HTML")


@SentryUserContext
async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Delete user account."""
    keyboard = [
        [
            InlineKeyboardButton("✅ Confirm Deletion", callback_data="delete_confirm"),
            InlineKeyboardButton("❌ Cancel", callback_data="delete_cancel"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Are you sure you want to delete your account? This action is irreversible and will delete all your data, including wallets and bots.",
        reply_markup=reply_markup,
    )


# Bot Management Commands
@SentryUserContext
async def create_bot_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Create a new bot"""
    user = update.effective_user
    logger.info(f"Create bot command from user {user.id}")

    # Get user info
    user_response = api_client.get_user_by_telegram_id(user.id)
    if not user_response or user_response.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_id = user_response["user_id"]

    # Get available (unassigned) wallets
    available_wallets_response = api_client.get_available_wallets(user_id)
    if available_wallets_response is None or (
        isinstance(available_wallets_response, dict)
        and available_wallets_response.get("error")
    ):
        await update.message.reply_text(
            f"❌ {user.first_name}, failed to get your wallets. Please try again later."
        )
        return

    # Extract available wallets from the response
    available_wallets = (
        available_wallets_response.get("wallets", [])
        if isinstance(available_wallets_response, dict)
        else available_wallets_response
    )
    if not available_wallets:
        # Create navigation keyboard for no available wallets case
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
            ],
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"❌ {user.first_name}, you need to create a wallet first!\n\n"
            f"<b>To create a trading bot, you need at least one wallet.</b>\n\n"
            f"Click 'Create Wallet' below to get started!",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Create wallet selection keyboard
    keyboard = []
    for i, wallet in enumerate(available_wallets):
        wallet_id = wallet["wallet_id"]
        wallet_name = wallet.get("name", f"Wallet {i + 1}")
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"{wallet_name}",
                    callback_data=f"select_wallet_{i}",
                )
            ]
        )

    # Add navigation buttons
    keyboard.append(
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
        ]
    )
    keyboard.append(
        [
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel"),
        ]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"🤖 <b>Create New Bot</b>\n\n"
        f"Select a wallet to assign to your bot:\n\n"
        f"<b>Available wallets:</b> {len(available_wallets)}",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


@SentryUserContext
async def bots_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """List user's bots"""
    user_id = update.effective_user.id
    bots = api_client.get_bots(user_id)

    if bots and not bots.get("error"):
        if not bots.get("data"):
            await update.message.reply_text(
                "You don't have any bots yet. Use /create_bot to create one."
            )
            return

        for bot in bots["data"]:
            bot_info = f"""
<b>Name:</b> {bot.get("name", "N/A")}
<b>Token:</b> {bot.get("token", "N/A")}
<b>Status:</b> {"Active" if bot.get("is_active") else "Inactive"}
<b>Size:</b> {bot.get("size", "N/A")}
<b>Leverage:</b> {bot.get("leverage", "N/A")}
"""
        keyboard = [
            [
                InlineKeyboardButton("✏️ Edit", callback_data=f"edit_bot_{bot['id']}"),
                InlineKeyboardButton(
                    "🗑️ Delete", callback_data=f"delete_bot_{bot['id']}"
                ),
            ],
            [
                InlineKeyboardButton(
                    "▶️ Activate", callback_data=f"activate_bot_{bot['id']}"
                )
                if not bot.get("is_active")
                else InlineKeyboardButton(
                    "⏸️ Deactivate", callback_data=f"deactivate_bot_{bot['id']}"
                ),
            ],
            [
                InlineKeyboardButton(
                    "🔧 Initialize", callback_data=f"init_bot_{bot['id']}"
                )
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            bot_info, reply_markup=reply_markup, parse_mode="HTML"
        )

    else:
        await update.message.reply_text(
            "Could not retrieve your bots. Please try again later."
        )


@SentryUserContext
async def delete_bot_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Delete a bot"""
    user = update.effective_user
    logger.info(f"Delete bot command from user {user.id}")

    # Get user info
    user_response = api_client.get_user_by_telegram_id(user.id)
    if user_response is None or (
        isinstance(user_response, dict) and user_response.get("error")
    ):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_id = user_response["user_id"]

    # Get user's bots
    bots_response = api_client.get_user_bots(user_id)
    if bots_response is None or (
        isinstance(bots_response, dict) and bots_response.get("error")
    ):
        await update.message.reply_text(
            f"❌ {user.first_name}, failed to get your bots. Please try again later."
        )
        return

    bots = bots_response
    if not bots:
        # Create navigation keyboard for no bots case
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"❌ {user.first_name}, you don't have any bots to delete!\n\n"
            f"<b>To delete a bot, you need to have at least one bot first.</b>\n\n"
            f"Click 'Create Bot' below to get started!",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Store bots in context
    context.user_data["current_bots"] = bots

    # Create bot selection keyboard
    keyboard = []
    for i, bot in enumerate(bots):
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"Delete {bot['name']} ({bot['exchange']})",
                    callback_data=f"del_bot_{i}",
                )
            ]
        )

    # Add navigation buttons
    keyboard.append(
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
        ]
    )
    keyboard.append(
        [
            InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
            InlineKeyboardButton("❌ Cancel", callback_data="delete_bot_cancel"),
        ]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"🗑️ <b>Delete Bot</b>\n\n"
        f"Select a bot to delete:\n\n"
        f"⚠️ <b>This will release the wallet for use with other bots.</b>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


@SentryUserContext
async def bot_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle bot management callback queries"""
    query = update.callback_query
    await query.answer()

    if query.data.startswith("select_wallet_"):
        # User selected a wallet, now show bot name selection
        selected_wallet_id = query.data.split("_")[2]
        context.user_data["selected_wallet_id"] = selected_wallet_id
        await show_bot_name_selection(query, context)

    elif query.data.startswith("bot_name_"):
        bot_name = query.data.split("_")[2]
        context.user_data["bot_name"] = bot_name
        await query.edit_message_text("Bot name updated.")
        await show_exchange_selection(query, context)

    elif query.data.startswith("exchange_"):
        exchange = query.data.split("_")[1]
        context.user_data["exchange"] = exchange
        await query.edit_message_text("Exchange updated.")
        await show_token_selection(query, context)

    elif query.data.startswith("token_"):
        token = query.data.split("_")[1]
        context.user_data["token"] = token
        await query.edit_message_text("Token updated.")
        await show_size_selection(query, context)

    elif query.data.startswith("size_"):
        size = query.data.split("_")[1]
        context.user_data["size"] = size
        await query.edit_message_text("Size updated.")
        await show_leverage_selection(query, context)

    elif query.data.startswith("leverage_"):
        leverage = query.data.split("_")[1]
        context.user_data["leverage"] = leverage
        await query.edit_message_text("Leverage updated.")
        await show_configuration_summary(query, context)

    elif query.data == "create_bot_final":
        await create_bot_from_config(query, context)

    elif query.data == "edit_bot_config":
        # Allow user to go back and edit
        await show_bot_name_selection(query, context)

    elif query.data.startswith("del_bot_"):
        bot_id = query.data.split("_")[2]
        keyboard = [
            [
                InlineKeyboardButton(
                    "✅ Yes, Delete", callback_data=f"confirm_del_bot_{bot_id}"
                ),
                InlineKeyboardButton("❌ Cancel", callback_data="delete_bot_cancel"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            "Are you sure you want to delete this bot? This cannot be undone.",
            reply_markup=reply_markup,
        )

    elif query.data.startswith("confirm_del_bot_"):
        bot_id = query.data.split("_")[3]
        user_id = update.effective_user.id
        response = api_client.delete_bot(user_id, bot_id)
        if response and not response.get("error"):
            await query.edit_message_text("Bot deleted successfully.")
        else:
            await query.edit_message_text("Failed to delete the bot. Please try again.")

    elif query.data == "delete_bot_cancel":
        await query.edit_message_text("Bot deletion cancelled.")

    elif query.data.startswith("edit_bot_"):
        bot_id = query.data.split("_")[2]
        context.user_data["edit_bot_id"] = bot_id
        # In a real scenario, you'd fetch the bot's current config
        # and pre-fill the selections. For simplicity, we'll restart the flow.
        await show_bot_name_selection(query, context)

    elif query.data.startswith("activate_bot_"):
        bot_id = query.data.split("_")[2]
        await activate_bot(query, context, bot_id)

    elif query.data.startswith("deactivate_bot_"):
        bot_id = query.data.split("_")[3]
        await deactivate_bot(query, context, bot_id)

    elif query.data.startswith("delete_bot_"):
        bot_id = query.data.split("_")[2]
        await delete_bot(query, context, bot_id)

    elif query.data.startswith("init_bot_"):
        bot_id = query.data.split("_")[2]
        await initialize_bot_from_bots_list(query, context, bot_id)


@SentryUserContext
async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle text input for various conversation states"""
    user = update.effective_user
    logger.info(f"Text input from user {user.id}: {update.message.text}")

    # Check conversation state
    conversation_state = context.user_data.get("conversation_state")
    logger.info(f"Conversation state: {conversation_state}")

    if conversation_state == "waiting_for_wallet_name":
        logger.info(f"Handling wallet name input for user {user.id}")
        await handle_wallet_name_input(update, context)
        return
    elif context.user_data.get("bot_config_step"):
        logger.info(f"Handling bot config step input for user {user.id}")
        await handle_bot_config_step(update, context)
        return

    # No active conversation
    logger.info(f"No active conversation for user {user.id}")
    return


# Bot Configuration Step Functions
@SentryUserContext
async def show_bot_name_selection(query, context):
    """Show bot name selection with predefined options"""
    # Predefined bot name suggestions
    bot_names = [
        "My Trading Bot",
        "ETH Trader",
        "BTC Bot",
        "Crypto Trader",
        "DeFi Bot",
        "Custom Name",
    ]

    keyboard = []
    for i, name in enumerate(bot_names):
        if name == "Custom Name":
            keyboard.append(
                [InlineKeyboardButton(f"✏️ {name}", callback_data=f"bot_name_custom")]
            )
        else:
            keyboard.append(
                [InlineKeyboardButton(f"🤖 {name}", callback_data=f"bot_name_{i}")]
            )

    keyboard.append(
        [InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel")]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Handle wallet display for editing vs new creation
    wallet_display = (
        "Selected Wallet: <code>Unknown</code>"
        if query.from_user.get("wallet_id") == "unknown"
        or not query.from_user.get("wallet_id")
        else f"Selected Wallet: <code>{str(query.from_user['wallet_id'])[:8]}...</code>"
    )

    await query.edit_message_text(
        f"🤖 <b>Bot Configuration - Step 1/5</b>\n\n"
        f"{wallet_display}\n\n"
        f"Choose a name for your bot:\n\n"
        f"<i>Select from popular options or choose custom to enter your own name.</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


@SentryUserContext
async def show_exchange_selection(query, context):
    """Show exchange selection"""
    keyboard = [
        [
            InlineKeyboardButton("OKX", callback_data="exchange_okx"),
            InlineKeyboardButton("Bybit", callback_data="exchange_bybit"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(
        "Select an exchange:", reply_markup=reply_markup, parse_mode="HTML"
    )


@SentryUserContext
async def show_token_selection(query, context):
    """Show token selection with popular options"""
    # Initialize bot_config if it doesn't exist
    if "bot_config" not in context.user_data:
        context.user_data["bot_config"] = {}

    # Popular tokens
    # NOTE: We don't support any tokens other than ETH, BTC and SOL for now
    # tokens = ["ETH", "BTC", "SOL", "AVAX", "MATIC", "ARB", "OP", "Custom Token"]
    tokens = ["ETH", "BTC", "SOL"]

    keyboard = []
    for i, token in enumerate(tokens):
        if token == "Custom Token":
            keyboard.append(
                [InlineKeyboardButton(f"✏️ {token}", callback_data="token_custom")]
            )
        else:
            keyboard.append(
                [InlineKeyboardButton(f"💰 {token}", callback_data=f"token_{i}")]
            )

    keyboard.append(
        [InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel")]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    bot_name = context.user_data["bot_config"].get("name", "Unknown")
    exchange = context.user_data["bot_config"].get("exchange", "Unknown")

    await query.edit_message_text(
        f"🤖 <b>Bot Configuration - Step 3/5</b>\n\n"
        f"Bot Name: <b>{bot_name}</b>\n"
        f"Exchange: <b>{exchange}</b>\n\n"
        f"Choose the token to trade:\n\n"
        f"<i>Select from popular tokens or choose custom to enter your own.</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


@SentryUserContext
async def show_size_selection(query, context):
    """Show position size selection"""
    keyboard = [
        [
            InlineKeyboardButton("10%", callback_data="size_10"),
            InlineKeyboardButton("25%", callback_data="size_25"),
            InlineKeyboardButton("50%", callback_data="size_50"),
        ],
        [InlineKeyboardButton("Custom Size", callback_data="size_custom")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text("Select position size:", reply_markup=reply_markup)


@SentryUserContext
async def show_leverage_selection(query, context):
    """Show leverage selection"""
    # Initialize bot_config if it doesn't exist
    if "bot_config" not in context.user_data:
        context.user_data["bot_config"] = {}

    # Common leverage options
    leverages = ["1x", "2x", "3x", "5x", "10x", "20x", "Custom Leverage"]

    keyboard = []
    for i, leverage in enumerate(leverages):
        if leverage == "Custom Leverage":
            keyboard.append(
                [InlineKeyboardButton(f"✏️ {leverage}", callback_data="leverage_custom")]
            )
        else:
            keyboard.append(
                [InlineKeyboardButton(f"⚡ {leverage}", callback_data=f"leverage_{i}")]
            )

    keyboard.append(
        [InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel")]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    bot_name = context.user_data["bot_config"].get("name", "Unknown")
    exchange = context.user_data["bot_config"].get("exchange", "Unknown")
    token = context.user_data["bot_config"].get("token", "Unknown")
    size = context.user_data["bot_config"].get("size", "Unknown")

    await query.edit_message_text(
        f"🤖 <b>Bot Configuration - Step 5/5</b>\n\n"
        f"Bot Name: <b>{bot_name}</b>\n"
        f"Exchange: <b>{exchange}</b>\n"
        f"Token: <b>{token}</b>\n"
        f"Size: <b>${size}</b>\n\n"
        f"Choose the leverage multiplier:\n\n"
        f"<i>Higher leverage = higher risk and potential returns.</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


@SentryUserContext
async def show_configuration_summary(query, context):
    """Show final configuration summary for confirmation"""
    bot_config = context.user_data
    summary_text = f"""
<b>Bot Configuration Summary:</b>

<b>Name:</b> {bot_config.get("bot_name", "N/A")}
<b>Exchange:</b> {bot_config.get("exchange", "N/A")}
<b>Token:</b> {bot_config.get("token", "N/A")}
<b>Size:</b> {bot_config.get("size", "N/A")}
<b>Leverage:</b> {bot_config.get("leverage", "N/A")}
"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Create Bot", callback_data="create_bot_final"),
            InlineKeyboardButton("✏️ Edit", callback_data="edit_bot_config"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(
        summary_text, reply_markup=reply_markup, parse_mode="HTML"
    )


@SentryUserContext
async def handle_bot_config_step(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle step-by-step bot configuration input"""
    user = update.effective_user
    message_text = update.message.text.strip()
    current_step = context.user_data.get("bot_config_step")

    if current_step == "name_custom":
        # Validate and store custom bot name
        if len(message_text) > 50:
            await update.message.reply_text(
                f"❌ Bot name is too long! Please keep it under 50 characters.\n\n"
                f"Please enter a shorter name:",
                parse_mode="HTML",
            )
            return

        if len(message_text) < 1:
            await update.message.reply_text(
                f"❌ Please enter a valid bot name:", parse_mode="HTML"
            )
            return

        # Store bot name and move to exchange selection
        context.user_data["bot_config"]["name"] = message_text
        context.user_data["bot_config_step"] = None

        # Create a fake query object for the exchange selection
        class FakeQuery:
            def __init__(self, message):
                self.message = message
                self.from_user = message.from_user

            async def edit_message_text(self, text, **kwargs):
                return await self.message.reply_text(text, **kwargs)

        fake_query = FakeQuery(update.message)
        await show_exchange_selection(fake_query, context)

    elif current_step == "token_custom":
        # Validate and store custom token
        if len(message_text) > 10:
            await update.message.reply_text(
                f"❌ Token symbol is too long! Please keep it under 10 characters.\n\n"
                f"Please enter a shorter token symbol:",
                parse_mode="HTML",
            )
            return

        if len(message_text) < 1:
            await update.message.reply_text(
                f"❌ Please enter a valid token symbol:", parse_mode="HTML"
            )
            return

        # Store token and move to size selection
        context.user_data["bot_config"]["token"] = message_text.upper()
        context.user_data["bot_config_step"] = None

        class FakeQuery:
            def __init__(self, message):
                self.message = message
                self.from_user = message.from_user

            async def edit_message_text(self, text, **kwargs):
                return await self.message.reply_text(text, **kwargs)

        fake_query = FakeQuery(update.message)
        await show_size_selection(fake_query, context)

    elif current_step == "size_custom":
        # Validate and store custom size
        try:
            size = int(message_text)
            if size <= 0:
                await update.message.reply_text(
                    f"❌ Size must be a positive number. Please enter a valid amount:",
                    parse_mode="HTML",
                )
                return
        except ValueError:
            await update.message.reply_text(
                f"❌ Please enter a valid number for size:", parse_mode="HTML"
            )
            return

        # Store size and move to leverage selection
        context.user_data["bot_config"]["size"] = str(size)
        context.user_data["bot_config_step"] = None

        class FakeQuery:
            def __init__(self, message):
                self.message = message
                self.from_user = message.from_user

            async def edit_message_text(self, text, **kwargs):
                return await self.message.reply_text(text, **kwargs)

        fake_query = FakeQuery(update.message)
        await show_leverage_selection(fake_query, context)

    elif current_step == "leverage_custom":
        # Validate and store custom leverage
        try:
            leverage = int(message_text)
            if leverage <= 0 or leverage > 100:
                await update.message.reply_text(
                    f"❌ Leverage must be between 1 and 100. Please enter a valid leverage:",
                    parse_mode="HTML",
                )
                return
        except ValueError:
            await update.message.reply_text(
                f"❌ Please enter a valid number for leverage:", parse_mode="HTML"
            )
            return

        # Store leverage and show summary
        context.user_data["bot_config"]["leverage"] = f"{leverage}x"
        context.user_data["bot_config_step"] = None

        class FakeQuery:
            def __init__(self, message):
                self.message = message
                self.from_user = message.from_user

            async def edit_message_text(self, text, **kwargs):
                return await self.message.reply_text(text, **kwargs)

        fake_query = FakeQuery(update.message)
        await show_configuration_summary(fake_query, context)


@SentryUserContext
async def create_bot_from_config(query, context):
    """Create bot from the collected configuration"""
    user = query.from_user
    config = context.user_data.get("bot_config", {})
    logger.info(f"Config to create bot from {config}")
    selected_wallet = context.user_data.get("selected_wallet")

    if not config:
        await query.edit_message_text(
            f"❌ Bot configuration missing. Please start over with /create_bot."
        )
        return

    if (
        not selected_wallet
        or not selected_wallet.get("wallet_id")
        or selected_wallet.get("wallet_id") == "unknown"
    ):
        await query.edit_message_text(
            f"❌ Wallet information missing. Please start over with /create_bot to select a wallet."
        )
        return

    try:
        # Validate all required fields
        required_fields = ["name", "exchange", "token", "size", "leverage"]
        missing_fields = [field for field in required_fields if not config.get(field)]

        if missing_fields:
            await query.edit_message_text(
                f"❌ Missing required fields: {', '.join(missing_fields)}\n\n"
                f"Please start over with /create_bot."
            )
            return

        # Parse numeric values
        try:
            size = int(config["size"])
            leverage_str = config["leverage"].replace("x", "")
            leverage = int(leverage_str)
        except (ValueError, AttributeError):
            await query.edit_message_text(
                f"❌ Invalid size or leverage values. Please start over with /create_bot."
            )
            return

        # Create bot data
        bot_data = {
            "name": config["name"],
            "wallet_id": selected_wallet["wallet_id"],
            "exchange": config["exchange"],  # Already properly formatted
            "token": config["token"].upper(),
            "size": size,
            "leverage": leverage,
            "meta_data": {"created_via": "telegram_bot", "telegram_user_id": user.id},
        }

        # Get user info
        user_response = api_client.get_user_by_telegram_id(user.id)
        if not user_response or user_response.get("error"):
            await query.edit_message_text(
                f"❌ {user.first_name}, user not found. Please try again."
            )
            return

        # Create bot via API
        result = api_client.create_bot(bot_data)
        logger.info(f"Create bot API response: {result}")

        if result and not result.get("error"):
            # Store bot creation data for wallet initialization
            context.user_data["pending_bot_init"] = {
                "bot_name": config["name"],
                "bot_id": result.get("bot_id"),
                "wallet_id": selected_wallet["wallet_id"],
                "exchange": config["exchange"],
                "token": config["token"].upper(),
                "size": size,
                "leverage": leverage,
            }

            # Get user info to fetch wallet keys
            user_response = api_client.get_user_by_telegram_id(user.id)
            if not user_response or user_response.get("error"):
                await query.edit_message_text(
                    f"❌ {user.first_name}, user not found. Please try again."
                )
                return

            user_id = user_response["user_id"]

            # Get user's wallet keys
            user_keys_response = api_client.get_user_keys(str(user_id))
            if not user_keys_response or user_keys_response.get("error"):
                await query.edit_message_text(
                    f"❌ <b>Failed to get wallet keys</b>\n\n"
                    f"Error: {user_keys_response.get('detail', 'Unknown error') if user_keys_response else 'No response'}\n\n"
                    f"Please try again later or contact support.",
                    parse_mode="HTML",
                )
                return

            # Find the selected wallet in the user's wallets
            selected_wallet_id = str(selected_wallet["wallet_id"])
            wallet_data = None
            for wallet in user_keys_response.get("wallets", []):
                if str(wallet["wallet_id"]) == selected_wallet_id:
                    wallet_data = wallet
                    break

            if not wallet_data:
                await query.edit_message_text(
                    f"❌ <b>Wallet not found in your account</b>\n\n"
                    f"Please select a different wallet or create a new one.",
                    parse_mode="HTML",
                )
                return

            # Extract private and public keys from wallet data
            private_key = wallet_data.get("private_key")
            public_key = wallet_data.get("public_key")

            if not private_key or not public_key:
                await query.edit_message_text(
                    f"❌ <b>Wallet keys not found</b>\n\n"
                    f"Your wallet doesn't have the required keys.\n"
                    f"Please contact support to set up your wallet properly.",
                    parse_mode="HTML",
                )
                return

            # Store keys for initialization
            context.user_data["private_key"] = private_key
            context.user_data["public_key"] = public_key

            # Add initialization button
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🚀 Initialize Bot", callback_data="init_bot_with_keys"
                    )
                ],
                [InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.edit_message_text(
                f"✅ <b>Bot Created Successfully!</b>\n\n"
                f"🤖 <b>Name:</b> {config['name']}\n"
                f"🏢 <b>Exchange:</b> {config['exchange']}\n"
                f"💰 <b>Token:</b> {config['token'].upper()}\n"
                f"📊 <b>Size:</b> ${size}\n"
                f"⚡ <b>Leverage:</b> {leverage}x\n"
                # f"💼 <b>Wallet:</b> <code>{str(selected_wallet['wallet_id'])[:8]}...</code>\n\n"
                f"<b>Wallet (name):</b> <code>{str(selected_wallet['name'])}</code>\n\n"
                f"<b>Wallet (Address):</b> <code>{str(selected_wallet['public_key'])}</code>\n\n"
                f"⚠️ <b>IMPORTANT: Bot Initialization Required</b>\n\n"
                f"To activate your bot, you need to initialize it with your wallet keys.\n\n"
                f"<b>Required Steps:</b>\n"
                f"1. Add funds to your account (minimum amount required)\n"
                f"2. Initialize bot with your wallet keys\n\n"
                f"<b>⚠️ SECURITY WARNING:</b>\n"
                f"Your private key is sensitive data. Never share it with anyone!\n\n"
                f"Click the button below to initialize your bot:",
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
        else:
            error_detail = (
                result.get("detail", "Unknown error") if result else "No response"
            )
            await query.edit_message_text(
                f"❌ <b>Failed to Create Bot</b>\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again later or contact support."
            )

        # Clear configuration data
        context.user_data.pop("bot_config", None)
        context.user_data.pop("bot_config_step", None)
        context.user_data.pop("selected_wallet", None)

    except Exception as e:
        logger.error(f"Error in create_bot_from_config: {e}")
        await query.edit_message_text(
            f"❌ An error occurred while creating your bot.\n\n"
            f"Please try again later or contact support."
        )


@SentryUserContext
async def initialize_bot_with_keys(query, context):
    """Initialize bot with wallet keys"""
    user_id = query.from_user.id
    wallet_id = context.user_data.get("selected_wallet_id")

    # Fetch wallet keys from your API
    wallet_keys = api_client.get_wallet_keys(user_id, wallet_id)
    if not wallet_keys or wallet_keys.get("error"):
        await query.edit_message_text(
            "Could not retrieve wallet keys. Please ensure the wallet is correctly configured."
        )
        return

        # This is a conceptual step. In a real scenario, you would pass these keys
        # to your trading backend to initialize the bot.
        # DO NOT expose private keys to the user or log them.

        # Simulate initialization
        await query.edit_message_text(
            "Bot is being initialized with your wallet keys..."
        )

    # In a real application, you'd get a confirmation from your backend.
    # For now, we'll just confirm that the process has started.
    await query.message.reply_text(
        "Initialization process started. You will be notified upon completion."
    )


@SentryUserContext
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log Errors caused by Updates."""
    logger.warning('Update "%s" caused error "%s"', update, context.error)


@SentryUserContext
async def activate_bot(query, context, bot_id):
    """Activate a bot"""
    user_id = query.from_user.id
    response = api_client.update_bot_status(user_id, bot_id, is_active=True)
    if response and not response.get("error"):
        await query.edit_message_text("Bot activated successfully.")
    else:
        await query.edit_message_text("Failed to activate bot.")


@SentryUserContext
async def deactivate_bot(query, context, bot_id):
    """Deactivate a bot"""
    user_id = query.from_user.id
    response = api_client.update_bot_status(user_id, bot_id, is_active=False)
    if response and not response.get("error"):
        await query.edit_message_text("Bot deactivated successfully.")
    else:
        await query.edit_message_text("Failed to deactivate bot.")


# TODO: Add confirmation
@SentryUserContext
async def delete_bot(query, context, bot_id):
    """Delete a bot"""
    user_id = query.from_user.id
    response = api_client.delete_bot(user_id, bot_id)
    if response and not response.get("error"):
        await query.edit_message_text("Bot deleted successfully.")
    else:
        await query.edit_message_text("Failed to delete bot.")


# TODO: Add initialize again button if initialization failed
@SentryUserContext
async def initialize_bot_from_bots_list(query, context, bot_id):
    """Initialize a bot from the bots list"""
    user_id = query.from_user.id

    # You might need to retrieve the wallet_id associated with this bot_id first
    # This is a conceptual step and depends on your API design
    # For now, we assume we have the wallet_id or can get it.
    # Let's say we get it from the bot details:
    bot_details = api_client.get_bot(user_id, bot_id)
    if not bot_details or bot_details.get("error"):
        await query.edit_message_text("Could not retrieve bot details.")
        return

    wallet_id = bot_details.get("wallet_id")
    if not wallet_id:
        await query.edit_message_text(
            "Wallet ID not found for this bot. Cannot initialize."
        )
        return

    context.user_data["selected_wallet_id"] = wallet_id
    await initialize_bot_with_keys(query, context)


def main() -> None:
    """Start the bot."""
    # Create the Application and pass it your bot's token
    from config import BOT_TOKEN

    token = BOT_TOKEN

    application = Application.builder().token(token).build()

    # Add command handlers
    application.add_handler(CommandHandler("start", start))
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
    application.add_handler(
        CallbackQueryHandler(delete_callback, pattern="^delete_(confirm|cancel)$")
    )
    application.add_handler(
        CallbackQueryHandler(
            bot_callback,
            pattern="^(select_wallet_|create_bot_|del_bot_|confirm_del_bot_|delete_bot_|bot_name_|exchange_|token_|size_|leverage_|edit_|create_bot_final|init_bot_with_keys|activate_bot_|deactivate_bot_|delete_bot_|init_bot_)",
        )
    )

    # Add message handler for bot configuration
    from telegram.ext import MessageHandler, filters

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
