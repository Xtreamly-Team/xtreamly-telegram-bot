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
    """Show user profile information."""
    user = update.effective_user

    # Get user data
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, profile not found.\n\n"
            "Use /start to create an account.",
            parse_mode="HTML",
        )
        return

    # Get user's wallet and bot counts
    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    wallets_response = api_client.get_user_wallets(user_uuid) if user_uuid else None
    bots_response = api_client.get_user_bots(user_uuid) if user_uuid else None

    wallet_count = 0
    bot_count = 0

    if wallets_response and not wallets_response.get("error"):
        wallet_count = wallets_response.get("total", 0)

    if bots_response and (
        isinstance(bots_response, list)
        or (isinstance(bots_response, dict) and not bots_response.get("error"))
    ):
        bot_count = len(bots_response)

    created_at = user_data.get("created_at", "Unknown")
    if isinstance(created_at, str):
        created_at = created_at.replace("<", "&lt;").replace(">", "&gt;")

    profile_text = f"""👤 <b>Your Profile</b>

<b>Personal Information:</b>
• User ID: {user.id}
• Username: @{user.username or "Not set"}
• First Name: {user.first_name}
• Language: {user.language_code or "Not set"}

<b>Account Information:</b>
• Account Status: ✅ Active
• Member Since: {created_at}

<b>Your Activity:</b>
• Total Wallets: {wallet_count}
• Total Trading Bots: {bot_count}

<b>Terms and Conditions:</b>
• By using this bot, you have accepted our Terms and Conditions"""

    keyboard = [
        [
            InlineKeyboardButton(
                "🔙 Account Management", callback_data="start_manage_account"
            ),
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
        ],
        [
            InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        profile_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def wallets_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """List user's wallets."""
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
        # No wallets found
        keyboard = [
            [
                InlineKeyboardButton("Create Bot", callback_data="start_create_bot"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"💼 <b>Your Wallets</b>\n\n"
            f"{user.first_name}, you don't have any wallets yet.\n\n"
            f"<b>Create your first wallet to get started!</b>",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Display wallets
    wallets_text = f"💼 <b>Your Wallets ({len(wallets)})</b>\n\n"

    for i, wallet in enumerate(wallets):
        wallet_id = wallet.get("wallet_id", "Unknown")
        wallet_name = wallet.get("name", f"Wallet {i + 1}")
        wallet_public_key = wallet.get("public_key")
        created_at = wallet.get("created_at", "Unknown")

        # Show only first 8 chars of wallet_id for display
        display_id = (
            f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
        )

        # Check bot assignment status
        bot_response = api_client.get_user_bots(str(user_id))
        assigned_bots = []

        if bot_response and (
            isinstance(bot_response, list)
            or (isinstance(bot_response, dict) and not bot_response.get("error"))
        ):
            for bot in bot_response:
                if bot.get("wallet_id") == wallet_id:
                    assigned_bots.append(bot.get("name", "Unnamed Bot"))

        status_icon = "🤖" if assigned_bots else "✅"
        status_text = (
            f"Assigned to: {', '.join(assigned_bots)}" if assigned_bots else "Available"
        )

        wallets_text += f"""<b>{i + 1}. {wallet_name}</b> {status_icon}
🆔 Address: <code>{wallet_public_key}</code>
📊 Status: {status_text}
📅 Created: {created_at}

"""

    # Create Arbiscan URL for this wallet
    arbiscan_url = f"https://arbiscan.io/address/{wallet_public_key}"

    keyboard = [
        [
            InlineKeyboardButton("🔍 View on Arbiscan", url=arbiscan_url),
        ],
        [
            InlineKeyboardButton("Create Bot", callback_data="start_create_bot"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        wallets_text, reply_markup=reply_markup, parse_mode="HTML"
    )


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

    # Create wallet data with ETH wallet name

    wallet_name = f"Etherium Wallet"

    wallet_data = {
        "user_id": user_id,
        "name": wallet_name,
        "meta_data": {"created_via": "telegram_bot", "telegram_user_id": user.id},
    }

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

    # Show creating message
    await update.message.reply_text(
        f"💼 <b>Creating New Wallet...</b>\n\n"
        f"{user.first_name}, creating your wallet <b>{wallet_name}</b>\n\n"
        f"Please wait...",
        parse_mode="HTML",
    )

    # Create wallet via API
    wallet_response = api_client.create_wallet(wallet_data)
    logger.info(f"Create wallet API response: {wallet_response}")

    if not wallet_response or wallet_response.get("error"):
        error_detail = (
            wallet_response.get("detail", "Unknown error")
            if wallet_response
            else "No response"
        )

        # Handle specific error cases
        await update.message.reply_text(
            f"❌ <b>Wallet Creation Failed</b>\n\n"
            f"{user.first_name}, you already have a wallet and can only have one wallet per account.\n\n"
            f"💡 <b>Options:</b>\n"
            f"• Use your existing wallet to create a bot\n"
            f"• Delete your current wallet and create a new one (/delete_wallet)",
            parse_mode="HTML",
        )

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

⚠️ <b>Important:</b> Your wallet is securely stored. Never share your private keys with anyone! You won't be able to see it later.

Use /wallets to view all your wallets."""

    # Create Arbiscan URL for the new wallet
    arbiscan_url = f"https://arbiscan.io/address/{public_key}"

    # Add useful action buttons
    keyboard = [
        [
            InlineKeyboardButton("🔍 View on Arbiscan", url=arbiscan_url),
        ],
        [
            InlineKeyboardButton("🤖 Create Bot", callback_data="start_create_bot"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        success_text, reply_markup=reply_markup, parse_mode="HTML"
    )
    logger.info(f"Created wallet {wallet_id} for user {user.id} ({user.username})")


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

    # Get user's wallet (each user has only one wallet now)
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

    # User has exactly one wallet (enforced by database constraint)
    wallet = wallets[0]
    context.user_data["selected_wallet"] = wallet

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
        import logging
        logger = logging.getLogger(__name__)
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
3. Activate the bot to start trading
"""
            primary_action = InlineKeyboardButton(
                "🔑 Initialize Bot", callback_data=f"initialize_bot_{bot['bot_id']}"
            )

        elif bot_initialized and not bot_active:
            # Bot initialized but not active - ready for activation
            status_emoji = "⏸️"
            status_text = "Ready to Activate"
            status_description = "Bot initialized and ready to trade"
            guidance = f"""
⏸️ <b>Bot Paused:</b> Your bot is set up but currently inactive

<i>Your bot has wallet keys and funds configured. Activate it to resume automated trading.</i>

<b>💰 Current Setup:</b>
• Wallet: Connected ✅
• Funds: ${bot.get("size", "N/A")} USDC available
• Exchange: Ready for trading

<b>Next Steps:</b>
1. Click "▶️ Activate Bot" to start trading
2. Monitor performance on the dashboard
3. Add more funds if needed for larger positions
"""
            primary_action = InlineKeyboardButton(
                "▶️ Activate Bot", callback_data=f"activate_bot_{bot['bot_id']}"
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
• Deactivate if you want to pause trading
"""
            primary_action = InlineKeyboardButton(
                "⏸️ Deactivate Bot", callback_data=f"deactivate_bot_{bot['bot_id']}"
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
    """List user's bots"""
    user = update.effective_user

    # Get user data to get the proper UUID
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    if not user_uuid:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID."
        )
        return

    try:
        bots = api_client.get_user_bots(user_uuid)
    except Exception as e:
        logger.error(f"Error getting user bots for user {user.id}: {e}")
        await update.message.reply_text(
            "❌ <b>Unable to retrieve your bots.</b>\n\n"
            "Please try again later."
        )
        return

    # Handle error responses
    if isinstance(bots, dict) and bots.get("error"):
        await update.message.reply_text(
            "❌ <b>Unable to retrieve your bots.</b>\n\n"
            "Please try again later."
        )
        return

    # Handle empty response or no bots
    if not bots or (isinstance(bots, list) and len(bots) == 0):
        await update.message.reply_text(
            "You don't have any bots yet. Use /create_bot to create one."
        )
        return

    # Handle both list and dict responses
    bot_list = bots if isinstance(bots, list) else bots.get("data", [])

    for bot in bot_list:
        # Ensure proper boolean conversion for bot status
        def str_to_bool(value):
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                return value.lower() in ('true', '1', 'yes', 'on')
            return bool(value)

        bot_initialized = str_to_bool(bot.get("is_initialized"))
        bot_active = str_to_bool(bot.get("is_active"))

        # Get wallet info for funding guidance
        wallets_response = api_client.get_user_wallets(user_uuid)
        wallet = wallets_response["wallets"][0]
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
3. Activate the bot to start trading
"""
            # Show both initialize and activate options for setup required bots
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🔑 Initialize Bot", callback_data=f"initialize_bot_{bot['bot_id']}"
                    ),
                    InlineKeyboardButton(
                        "▶️ Activate Bot", callback_data=f"activate_bot_{bot['bot_id']}"
                    ),
                ],
                [
                    InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

        elif not bot_initialized and bot_active:
            # Normal state: Bot is created and active but needs initialization (wallet setup + funding)
            status_emoji = "🔑"
            status_text = "Ready for Setup"
            status_description = "Bot is configured and ready for wallet initialization"
            guidance = f"""
🔑 <b>Setup Required:</b> Initialize your bot to start trading

<i>Your bot is created and ready to trade, but needs wallet connection and funding.</i>

<b>Next Steps:</b>
1. Add funds to: <code>{wallet_address}</code>
2. Click "🔑 Initialize Bot" to connect wallet
3. Bot will start trading automatically after setup
"""
            # Show both initialize and deactivate options for active bots
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🔑 Initialize Bot", callback_data=f"initialize_bot_{bot['bot_id']}"
                    ),
                    InlineKeyboardButton(
                        "⏸️ Deactivate Bot", callback_data=f"deactivate_bot_{bot['bot_id']}"
                    ),
                ],
                [
                    InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

        elif bot_initialized and not bot_active:
            # Bot initialized but not active - ready for activation
            status_emoji = "⏸️"
            status_text = "Ready to Activate"
            status_description = "Bot initialized and ready to trade"
            guidance = f"""
⏸️ <b>Bot Paused:</b> Your bot is set up but currently inactive

<i>Your bot has wallet keys and funds configured. Activate it to resume automated trading.</i>

<b>💰 Current Setup:</b>
• Wallet: Connected ✅
• Funds: ${bot.get("size", "N/A")} USDC available
• Exchange: Ready for trading

<b>Next Steps:</b>
1. Click "▶️ Activate Bot" to start trading
2. Monitor performance on the dashboard
3. Add more funds if needed for larger positions
"""
            primary_action = InlineKeyboardButton(
                "▶️ Activate Bot", callback_data=f"activate_bot_{bot['bot_id']}"
            )
            secondary_action = InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url)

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
• Deactivate if you want to pause trading
"""
            primary_action = InlineKeyboardButton(
                "⏸️ Deactivate Bot", callback_data=f"deactivate_bot_{bot['bot_id']}"
            )
            secondary_action = InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url)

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
            secondary_action = InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url)

        # Create bot info display with status-specific styling
        bot_info = f"""
🤖 <b>{bot.get("name", "N/A")}</b>

<b>Configuration:</b>
• 💰 Token: {bot.get("token", "N/A")}
• 📊 Size: ${bot.get("size", "N/A")}
• ⚡ Leverage: {bot.get("leverage", "N/A")}x
• 🏢 Exchange: {bot.get("exchange", "N/A")}

<b>Status:</b> {status_emoji} <b>{status_text}</b>
{status_description}

{guidance}
"""

        # Create action buttons based on bot status (use custom keyboard if already defined)
        if 'reply_markup' not in locals():
            keyboard = [
                [primary_action, secondary_action],
                [InlineKeyboardButton("🗑️ Delete Bot", callback_data=f"delete_bot_{bot['bot_id']}")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            bot_info, reply_markup=reply_markup, parse_mode="HTML"
        )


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
