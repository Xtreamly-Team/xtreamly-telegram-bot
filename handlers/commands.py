"""
Command handlers for the Telegram bot.
"""
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from decorators import SentryUserContext
from services.api_client import api_client

logger = logging.getLogger(__name__)


@SentryUserContext
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user

    # Check if user exists
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        # New user - show signup flow
        keyboard = [
            [
                InlineKeyboardButton("📋 Terms & Conditions", callback_data="consent_terms"),
                InlineKeyboardButton("✅ I Agree", callback_data="consent_agree"),
            ],
            [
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
            [
                InlineKeyboardButton("🗑️ Delete Options", callback_data="start_delete"),
                InlineKeyboardButton("👤 Delete Account", callback_data="start_delete_account"),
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
• /help - See all available commands"""

        await update.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )


@SentryUserContext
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


@SentryUserContext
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


@SentryUserContext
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
    wallets_response = (
        api_client.get_user_wallets(user_uuid) if user_uuid else None
    )
    bots_response = api_client.get_user_bots(user_uuid) if user_uuid else None

    wallet_count = 0
    bot_count = 0

    if wallets_response and not wallets_response.get("error"):
        wallet_count = wallets_response.get("total", 0)

    if bots_response and (isinstance(bots_response, list) or (isinstance(bots_response, dict) and not bots_response.get("error"))):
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
            InlineKeyboardButton("🔙 Account Management", callback_data="start_manage_account"),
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


@SentryUserContext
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
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
            ],
            [
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
                InlineKeyboardButton("👤 Account Settings", callback_data="start_manage_account"),
            ],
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
            f"{str(wallet_id)[:8]}..."
            if len(str(wallet_id)) > 8
            else str(wallet_id)
        )

        # Check bot assignment status
        bot_response = api_client.get_user_bots(str(user_id))
        assigned_bots = []

        if bot_response and (isinstance(bot_response, list) or (isinstance(bot_response, dict) and not bot_response.get("error"))):
            for bot in bot_response:
                if bot.get("wallet_id") == wallet_id:
                    assigned_bots.append(bot.get("name", "Unnamed Bot"))

        status_icon = "🤖" if assigned_bots else "✅"
        status_text = f"Assigned to: {', '.join(assigned_bots)}" if assigned_bots else "Available"

        wallets_text += f"""<b>{i + 1}. {wallet_name}</b> {status_icon}
🆔 Address: <code>{wallet_public_key}</code>
📊 Status: {status_text}
📅 Created: {created_at}

"""

    keyboard = [
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("➕ Create Wallet", callback_data="start_create_wallet"),
        ],
        [
            InlineKeyboardButton("🗑️ Delete Wallet", callback_data="start_delete_wallet"),
            InlineKeyboardButton("👤 Account Settings", callback_data="start_manage_account"),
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

    # Create wallet data with auto-generated name
    import time
    timestamp = int(time.time())
    wallet_name = f"Wallet_{timestamp}"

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
        f"{user.first_name}, creating your wallet with auto-generated name: <b>{wallet_name}</b>\n\n"
        f"Please wait...",
        reply_markup=reply_markup,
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

    await update.message.reply_text(success_text, parse_mode="HTML")
    logger.info(
        f"Created wallet {wallet_id} for user {user.id} ({user.username})"
    )


@SentryUserContext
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
            f"{str(wallet_id)[:8]}..."
            if len(str(wallet_id)) > 8
            else str(wallet_id)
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

    # Store available wallets in context for later use
    context.user_data["available_wallets"] = available_wallets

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

    bots = api_client.get_user_bots(user_uuid)

    # Handle error responses
    if isinstance(bots, dict) and bots.get("error"):
        await update.message.reply_text(
            "Could not retrieve your bots. Please try again later."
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
            bot_info = f"""
<b>Name:</b> {bot.get("name", "N/A")}
<b>Token:</b> {bot.get("token", "N/A")}
<b>Status:</b> {"Active" if bot.get("is_active") else "Inactive"}
<b>Size:</b> {bot.get("size", "N/A")}
<b>Leverage:</b> {bot.get("leverage", "N/A")}
"""
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🗑️ Delete", callback_data=f"delete_bot_{bot['bot_id']}"
                    ),
                ],
                [
                    InlineKeyboardButton(
                        "▶️ Activate", callback_data=f"activate_bot_{bot['bot_id']}"
                    )
                    if not bot.get("is_active")
                    else InlineKeyboardButton(
                        "⏸️ Deactivate", callback_data=f"deactivate_bot_{bot['bot_id']}"
                    ),
                ],
                [
                    InlineKeyboardButton(
                        "🔧 Initialize", callback_data=f"init_bot_{bot['bot_id']}"
                    )
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                bot_info, reply_markup=reply_markup, parse_mode="HTML"
            )

    # Add navigation footer consistent with inline My Bots view
    if bot_list:
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton("👤 Account Settings", callback_data="start_manage_account"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "🤖 <b>Your Bots</b>", reply_markup=reply_markup, parse_mode="HTML"
        )
    else:
        await update.message.reply_text(
            "Could not retrieve your bots. Please try again later."
        )


@SentryUserContext
async def delete_bot_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle delete bot command."""
    user_id = update.effective_user.id

    # Get user's bots
    bots_response = api_client.get_user_bots(str(user_id))

    if not bots_response or (isinstance(bots_response, dict) and bots_response.get("error")):
        await update.message.reply_text(
            "❌ Unable to retrieve your bots. Please try again later."
        )
        return

    bots = bots_response if isinstance(bots_response, list) else []

    if not bots:
        await update.message.reply_text(
            "You don't have any bots to delete."
        )
        return

    # Create keyboard for bot selection
    keyboard = []
    for bot in bots:
        bot_id = bot.get("id")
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


@SentryUserContext
async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle delete command - show delete options."""
    user = update.effective_user

    keyboard = [
        [
            InlineKeyboardButton("💼 Delete Wallet", callback_data="start_delete_wallet"),
            InlineKeyboardButton("🤖 Delete Bot", callback_data="start_delete_bot"),
        ],
        [
            InlineKeyboardButton("👤 Delete Account", callback_data="start_delete_account"),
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


@SentryUserContext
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
            InlineKeyboardButton("👤 Account Settings", callback_data="start_manage_account"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"✅ {user.first_name}, operation cancelled.\n\n"
        f"You can start a new operation anytime.",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )
