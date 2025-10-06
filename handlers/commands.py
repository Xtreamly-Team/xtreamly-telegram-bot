"""
Command handlers for the Telegram bot.
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from config import DASHBOARD_BASE_URL

# from decorators import SentryUserContext
from services.api_client import api_client

logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user

    # Check if user exists
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        # New user - show signup flow
        keyboard = [
            [
                InlineKeyboardButton(
                    "📋 Terms & Conditions", callback_data="consent_terms"
                ),
            ],
            [
                InlineKeyboardButton("✅ I Agree", callback_data="consent_agree"),
                InlineKeyboardButton("❌ I Disagree", callback_data="consent_disagree"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"👋 <b>Welcome to Xtreamly!</b>\n\n"
            f"Hello {user.first_name}! I'm your trading bot assistant.\n\n"
            f"<b>Before we begin, please review and accept our Terms and Conditions.</b>\n\n"
            f"📋 <b>Terms & Conditions:</b>\n"
            f"• By using this bot, you agree to our trading policies\n"
            f"• You are responsible for your trading decisions\n"
            f"• We provide tools, not financial advice\n"
            f"• Risk management is your responsibility\n\n"
            f"<b>Ready to get started?</b>",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
    else:
        # Existing user - show main menu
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
• /help - See all available commands"""

        await update.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )


async def dashboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a link to the user's dashboard."""
    user = update.effective_user

    # Get user data
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_id = user_data.get("user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID."
        )
        return

    # Get user's wallet
    wallets_response = api_client.get_user_wallets(user_id)
    if not wallets_response or wallets_response.get("error") or not wallets_response.get("wallets"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you don't have any wallets yet. Use /create_wallet to create one."
        )
        return
    
    wallet = wallets_response["wallets"][0]
    wallet_address = wallet.get("public_key")

    # Get user's bot
    bots_response = api_client.get_user_bots(user_id)
    if not bots_response or (isinstance(bots_response, dict) and bots_response.get("error")) or not bots_response:
        await update.message.reply_text(
            f"❌ {user.first_name}, you don't have any bots yet. Use /create_bot to create one."
        )
        return

    bot = bots_response[0] if isinstance(bots_response, list) and bots_response else None
    if not bot:
        await update.message.reply_text(
            f"❌ {user.first_name}, you don't have any bots yet. Use /create_bot to create one."
        )
        return

    exchange = bot.get("exchange").lower()

    if not wallet_address or not exchange:
        await update.message.reply_text(
            "Could not retrieve all the necessary information to generate your dashboard link."
        )
        return

    dashboard_url = f"{DASHBOARD_BASE_URL}?wallet={wallet_address}&exchange={exchange}"

    keyboard = [
        [
            InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url),
        ],
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "Click the button below to view your wallet dashboard:",
        reply_markup=reply_markup
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    help_text = """<b>Xtreamly Bot Commands:</b>

<b>Account Management:</b>
• /start - Initialize or return to main menu
• /profile - View your profile information

<b>Wallet Management:</b>
• /wallets - View all your wallets
• /create_wallet - Create a new wallet
• /delete_wallet - Delete a wallet

<b>Bot Management:</b>
• /bots - View all your trading bots
• /create_bot - Create a new trading bot
• /delete_bot - Delete a bot

<b>Utilities:</b>
• /status - Check bot and API status
• /help - Show this help message
• /cancel - Cancel current operation

<b>Support:</b>
For technical support, please contact our team.

<b>⚠️ Important:</b>
• Never share your private keys
• Always verify transactions before confirming
• This bot is for educational purposes only"""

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


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Check API connectivity and bot status."""
    # Check API health
    api_healthy = api_client.health_check()

    if api_healthy:
        status_text = f"""🟢 <b>Bot Status: Online</b>

✅ API Connection: Connected
✅ Database: Available
✅ Bot Services: Operational

<b>System Information:</b>
• Environment: Development
• API Endpoint: Active
• Bot Version: 1.0.0

Everything is working normally!"""
    else:
        status_text = f"""🔴 <b>Bot Status: Issues Detected</b>

❌ API Connection: Failed
❌ Database: Unavailable

Please check the system status and try again later."""

    await update.message.reply_text(status_text, parse_mode="HTML")


async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show user profile information - delegates to shared function."""
    from handlers.account_handlers import show_account_management_impl
    
    user = update.effective_user
    await show_account_management_impl(user, update.message, is_from_command=True)


async def wallets_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """List user's wallets - delegates to shared function."""
    from handlers.wallet_handlers import show_wallets_dashboard_impl
    
    user = update.effective_user
    await show_wallets_dashboard_impl(user, update.message)


async def create_wallet_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Create a new wallet for the user - delegates to shared function."""
    from handlers.callbacks import create_wallet_impl
    
    user = update.effective_user
    await create_wallet_impl(user, update.message, is_from_command=True)


async def delete_wallet_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """List wallets for deletion."""
    user = update.effective_user

    # Get user data
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_id = user_data.get("user_id")
    wallets_response = api_client.get_user_wallets(user_id) if user_id else None

    if not wallets_response or wallets_response.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to retrieve your wallets.\n\n"
            "Please try again later."
        )
        return

    wallets = wallets_response.get("wallets", [])
    if not wallets:
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"💼 <b>Delete Wallet</b>\n\n"
            f"{user.first_name}, you don't have any wallets to delete.",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Create wallet deletion keyboard
    keyboard = []
    wallet_mapping = {}

    for i, wallet in enumerate(wallets):
        wallet_id = wallet.get("wallet_id")
        wallet_name = wallet.get("name", f"Wallet {i + 1}")

        # Show only first 8 chars of wallet_id for display
        display_id = (
            f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
        )

        # Create mapping for callback handling
        callback_data = f"del_w_{i}"
        wallet_mapping[callback_data] = wallet_id

        keyboard.append(
            [
                InlineKeyboardButton(
                    f"🗑️ {wallet_name} ({display_id})",
                    callback_data=callback_data,
                )
            ]
        )

    # Store mapping in context
    context.user_data["wallet_mapping"] = wallet_mapping

    keyboard.append(
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("❌ Cancel", callback_data="delete_wallet_cancel"),
        ]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"🗑️ <b>Delete Wallet</b>\n\n"
        f"{user.first_name}, select a wallet to delete:\n\n"
        f"<b>⚠️ Warning:</b> This action cannot be undone!",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def create_bot_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Create a new bot using simplified flow"""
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

    # Get user's wallets (each user can have up to 2 wallets now)
    wallets_response = api_client.get_user_wallets(user_id)
    if not wallets_response or (
        isinstance(wallets_response, dict) and wallets_response.get("error")
    ):
        # Create wallet first if user doesn't have one
        await update.message.reply_text(
            f"❌ {user.first_name}, you need a wallet first.\n\n"
            f"Use /create_wallet to create your wallet, then come back to create a bot."
        )
        return

    wallets = (
        wallets_response
        if isinstance(wallets_response, list)
        else wallets_response.get("wallets", [])
    )
    if not wallets:
        await update.message.reply_text(
            f"❌ {user.first_name}, you need a wallet first.\n\n"
            f"Use /create_wallet to create your wallet, then come back to create a bot."
        )
        return

    # Handle wallet selection for bot creation
    if len(wallets) == 1:
        # User has only one wallet, use it
        wallet = wallets[0]
        context.user_data["selected_wallet"] = wallet
    elif len(wallets) > 1:
        # User has multiple wallets, show selection
        await show_wallet_selection_for_bot(update, context, wallets)
        return
    else:
        # No wallets found
        await update.message.reply_text(
            f"❌ {user.first_name}, you need a wallet first.\n\n"
            f"Use /create_wallet to create your wallet, then come back to create a bot."
        )
        return

    # Check if wallet already has a bot
    bots_response = api_client.get_user_bots(user_id)
    bots = bots_response if isinstance(bots_response, list) else []

    if bots:
        # User already has a bot - show management options with status-aware messaging
        bot = bots[0]
        # Ensure proper boolean conversion for bot status
        def str_to_bool(value):
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                return value.lower() in ('true', '1', 'yes', 'on')
            return bool(value)

        # Debug: Log the raw values to understand what we're getting
        logger.info(f"Bot data keys: {list(bot.keys())}")
        logger.info(f"is_initialized raw: {bot.get('is_initialized')} (type: {type(bot.get('is_initialized'))})")
        logger.info(f"is_active raw: {bot.get('is_active')} (type: {type(bot.get('is_active'))})")

        bot_initialized = str_to_bool(bot.get("is_initialized"))
        bot_active = str_to_bool(bot.get("is_active"))

        logger.info(f"bot_initialized converted: {bot_initialized}")
        logger.info(f"bot_active converted: {bot_active}")

        # Get wallet info for funding guidance
        wallet_address = wallet.get("public_key")
        exchange = bot.get("exchange").lower()
        dashboard_url = f"{DASHBOARD_BASE_URL}?wallet={wallet_address}&exchange={exchange}"

        # Determine bot status and appropriate messaging
        if not bot_initialized and not bot_active:
            # Bot created but not initialized - needs wallet keys
            status_emoji = "🔧"
            status_text = "Setup Required"
            status_description = "Bot created but needs wallet initialization"
            guidance = f"""
⚠️ <b>Action Required:</b> Initialize your bot with wallet keys

<i>Your bot is ready to be set up. You need to connect it to your wallet before it can start trading.</i>

<b>💰 After Initialization:</b>
• You'll need to add funds to your wallet
• Required: ${bot.get("size", "N/A")} USDC + gas fees
• Send funds to: <code>{wallet_address}</code>

<b>Next Steps:</b>
1. Click "🔑 Initialize Bot" to connect your wallet
2. Add funds to your wallet address
3. Start the bot to begin trading
"""
            primary_action = InlineKeyboardButton(
                "🔑 Initialize Bot", callback_data=f"initialize_bot_{bot['bot_id']}"
            )

        elif bot_initialized and not bot_active:
            # Bot initialized but not active - ready for activation
            status_emoji = "⏸️"
            status_text = "Ready to Start"
            status_description = "Bot initialized and ready to trade"
            guidance = f"""
⏸️ <b>Bot Paused:</b> Your bot is set up but currently inactive

<i>Your bot has wallet keys and funds configured. Start it to resume automated trading.</i>

<b>💰 Current Setup:</b>
• Wallet: Connected ✅
• Funds: ${bot.get("size", "N/A")} USDC available
• Exchange: Ready for trading

<b>Next Steps:</b>
1. Click "▶️ Start Bot" to start trading
2. Monitor performance on the dashboard
3. Add more funds if needed for larger positions
"""
            primary_action = InlineKeyboardButton(
                "▶️ Start Bot", callback_data=f"activate_bot_{bot['bot_id']}"
            )

        elif bot_initialized and bot_active:
            # Bot is fully operational
            status_emoji = "🚀"
            status_text = "Active & Trading"
            status_description = "Bot is active and trading"
            guidance = f"""
✅ <b>Bot Active:</b> Your trading bot is running and managing positions!

<i>Your bot is actively trading on the exchange. Check the dashboard for performance and current positions.</i>

<b>💰 To Increase Position Size:</b>
• Current size: ${bot.get("size", "N/A")}
• Add more USDC to: <code>{wallet_address}</code>
• Bot will automatically use additional funds

<b>Management Options:</b>
• Monitor performance and P&L
• Add more funds for larger positions
• Stop if you want to pause trading
"""
            primary_action = InlineKeyboardButton(
                "⏸️ Stop Bot", callback_data=f"deactivate_bot_{bot['bot_id']}"
            )

        else:
            # Fallback - shouldn't happen normally
            status_emoji = "❓"
            status_text = "Unknown Status"
            status_description = "Bot status unclear"
            guidance = f"""
⚠️ <b>Status Unknown:</b> Please contact support if this persists.

<i>There may be an issue with your bot's configuration.</i>
"""
            primary_action = InlineKeyboardButton("🔄 Check Status", callback_data=f"initialize_bot_{bot['bot_id']}")

        keyboard = [
            [primary_action, InlineKeyboardButton("🗑️ Delete", callback_data=f"delete_bot_{bot['bot_id']}")],
            [InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url)],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"🤖 <b>You already have an Ethereum Trading Bot!</b>\n\n"
            f"📈 <b>Exchange:</b> {bot['exchange']}\n"
            f"💰 <b>Token:</b> {bot['token']}\n"
            f"⚡ <b>Leverage:</b> {bot['leverage']}x\n"
            f"📊 <b>Size:</b> ${bot['size']}\n"
            f"🔄 <b>Status:</b> {status_emoji} <b>{status_text}</b>\n"
            f"{status_description}\n\n"
            f"{guidance}\n"
            f"Choose an action below:",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # No bot exists - ask for exchange selection
    context.user_data["bot_config"] = {}
    context.user_data["bot_config_step"] = "exchange"

    keyboard = [
        [
            InlineKeyboardButton("🔷 GMX", callback_data="bot_exchange_gmx"),
            InlineKeyboardButton(
                "⚡ HyperLiquid", callback_data="bot_exchange_hyperliquid"
            ),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"✅ <b>Wallet:</b> {wallet['name']}\n\n"
        f"🔄 <b>Step 1/2: Choose Exchange</b>\n\n"
        f"Which exchange would you like to run your ETH bot on?\n\n"
        f"<b>📋 Bot Configuration:</b>\n"
        f"• Token: ETH\n"
        f"• Leverage: Selectable (1x-20x)\n",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def bots_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """List user's bots - delegates to shared function."""
    from handlers.bot_handlers import show_bots_dashboard_impl
    
    user = update.effective_user
    await show_bots_dashboard_impl(user, update.message)


async def delete_bot_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle delete bot command."""
    user_id = update.effective_user.id

    # Get user data to get the proper UUID
    user_data = api_client.get_user(user_id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {update.effective_user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    if not user_uuid:
        await update.message.reply_text(
            f"❌ {update.effective_user.first_name}, unable to get your user ID."
        )
        return

    # Get user's bots
    try:
        bots_response = api_client.get_user_bots(user_uuid)
    except Exception as e:
        logger.error(f"Error getting user bots for user {user_id}: {e}")
        await update.message.reply_text(
            "❌ <b>Unable to retrieve your bots.</b>\n\n"
            "Please try again later."
        )
        return

    if not bots_response or (
        isinstance(bots_response, dict) and bots_response.get("error")
    ):
        await update.message.reply_text(
            "❌ Unable to retrieve your bots. Please try again later."
        )
        return

    bots = bots_response if isinstance(bots_response, list) else []

    if not bots:
        await update.message.reply_text("You don't have any bots to delete.")
        return

    # Create keyboard for bot selection
    keyboard = []
    for bot in bots:
        bot_id = bot.get("bot_id")
        bot_name = bot.get("name", "Unnamed Bot")
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"🗑️ {bot_name}",
                    callback_data=f"delete_bot_{bot_id}",
                )
            ]
        )

    keyboard.append(
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("❌ Cancel", callback_data="delete_bot_cancel"),
        ]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"🗑️ <b>Delete Bot</b>\n\n"
        f"Select a bot to delete:\n\n"
        f"<b>⚠️ Warning:</b> This action cannot be undone!",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle delete command - show delete options."""
    user = update.effective_user

    keyboard = [
        [
            InlineKeyboardButton(
                "💼 Delete Wallet", callback_data="start_delete_wallet"
            ),
            InlineKeyboardButton("🤖 Delete Bot", callback_data="start_delete_bot"),
        ],
        [
            InlineKeyboardButton(
                "👤 Delete Account", callback_data="start_delete_account"
            ),
        ],
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("❌ Cancel", callback_data="cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"🗑️ <b>Delete Options</b>\n\n"
        f"{user.first_name}, what would you like to delete?\n\n"
        f"<b>⚠️ Warning:</b> These actions cannot be undone!",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Cancel current operation."""
    user = update.effective_user

    # Clear any stored data
    context.user_data.clear()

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
        f"✅ {user.first_name}, operation cancelled.\n\n"
        f"You can start a new operation anytime.",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def show_wallet_selection_for_bot(update, context, wallets):
    """Show wallet selection interface for bot creation"""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    keyboard = []
    wallet_mapping = {}

    for i, wallet in enumerate(wallets):
        wallet_id = wallet.get("wallet_id")
        wallet_address = wallet.get("public_key", "Unknown")[:10] + "..."

        # Use simplified naming: Wallet {number}
        wallet_name = f"Wallet {i + 1}"

        # Check if wallet is already assigned to a bot
        is_assigned = wallet.get("is_assigned", False)
        status_icon = "🤖" if is_assigned else "✅"
        status_text = " (In Use)" if is_assigned else " (Available)"

        button_text = f"{status_icon} {wallet_name} - {wallet_address}{status_text}"
        callback_data = f"select_wallet_for_bot_{i}"

        keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
        wallet_mapping[i] = wallet

    # Add cancel button
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel_bot_creation")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    # Store wallet mapping for later use
    context.user_data["available_wallets_for_bot"] = wallet_mapping

    await update.message.reply_text(
        "🤖 <b>Select a Wallet for Your Bot</b>\n\n"
        "Choose which wallet you'd like to use for your trading bot:\n\n"
        "<i>Note: Wallets marked with 🤖 are already assigned to bots</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )
