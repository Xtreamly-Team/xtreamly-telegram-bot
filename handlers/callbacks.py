"""
Callback query handlers for the Telegram bot.
Main callback router - delegates to specialized handler modules.
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from config import DASHBOARD_BASE_URL
from services.api_client import api_client

# Import modular handlers
from handlers.wallet_handlers import show_wallets_dashboard, show_private_key, show_single_wallet_info
from handlers.bot_handlers import (
    show_bots_dashboard,
    view_bot_detail,
    start_automated_trading,
    activate_bot,
    deactivate_bot,
    delete_bot,
    initialize_bot_from_bots_list,
    create_bot_for_specific_wallet,
    create_bot_from_callback,
)
from handlers.account_handlers import (
    show_account_management,
    show_delete_account_confirmation,
    confirm_delete_account,
)

logger = logging.getLogger(__name__)


async def start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle start menu callbacks."""
    query = update.callback_query
    await query.answer()
    try:
        logger.info(
            f"[start_callback] data={getattr(update.callback_query, 'data', None)}"
        )
    except Exception:
        pass

    user = query.from_user

    if query.data == "start_over":
        # Show the main start dashboard with both buttons always visible
        # Check if user has any bots
        user_data = api_client.get_user(user.id)
        has_bots = False
        if user_data and not user_data.get("error"):
            user_id = user_data.get("user_id")
            if user_id:
                bots_response = api_client.get_user_bots(user_id)
                if bots_response and isinstance(bots_response, list) and len(bots_response) > 0:
                    has_bots = True
        
        # Build keyboard based on whether user has bots
        keyboard = [
            [
                InlineKeyboardButton(
                    "➕ Create Bot", callback_data="start_create_bot"
                ),
            ],
        ]
        
        if has_bots:
            keyboard.append([
                InlineKeyboardButton("🤖 Manage My Bots", callback_data="start_bots"),
            ])
        
        keyboard.append([
            InlineKeyboardButton("⚙️ Settings", callback_data="show_other_commands"),
            # InlineKeyboardButton("🆘 Support", callback_data="show_support"),
        ])
        
        reply_markup = InlineKeyboardMarkup(keyboard)

        welcome_message = f"""👋 <b>Welcome back, {user.first_name}!</b>

<b>🤖 Your xTrader Dashboard</b>

<b>What is xTrader?</b>
xTrader is your automated trading companion powered by Xtreamly. It executes smart trading strategies on decentralized exchanges 24/7, managing positions and monitoring markets while you focus on what matters.

<b>✨ What You Can Do:</b>
• Create up to <b>2 automated trading bots</b>
• Trade ETH perpetuals on GMX and HyperLiquid
• Customize leverage (1x-20x) for your strategy
• Monitor real-time performance via dashboard
• Manage secure wallets and private keys

<b>🚀 Ready to trade?</b>
Create new bots or manage your existing ones below.
"""

        await query.message.edit_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )

    elif query.data.startswith("start_automated_trading_"):
        # Route to bot handler
        await start_automated_trading(query, context)
    elif query.data == "show_other_commands":
        await show_other_commands_menu(query, context)
    elif query.data == "start_wallets":
        await show_wallets_dashboard(query, context)
    elif query.data == "start_bots":
        await show_bots_dashboard(query, context)
    elif query.data == "start_create_bot":
        await create_bot_from_callback(query, context)
    elif query.data == "create_bot_from_callback":
        await create_bot_from_callback(query, context)
    elif query.data.startswith("create_bot_for_wallet_"):
        # Extract wallet_id and create bot for that specific wallet
        wallet_id = query.data.replace("create_bot_for_wallet_", "")
        logger.info(
            f"Extracted wallet_id: {wallet_id}, calling create_bot_for_specific_wallet"
        )
        await create_bot_for_specific_wallet(query, context, wallet_id)
    elif query.data == "start_manage_account":
        await show_account_management(query, context)
    elif query.data == "show_help":
        await show_help_callback(query, context)
    elif query.data == "show_status":
        await show_status_callback(query, context)
    elif query.data == "show_support":
        await show_support(query, context)
    elif query.data == "start_delete":
        await show_delete_options(query, context)
    elif query.data == "start_delete_bot":
        await show_delete_bot_selection(query, context)
    elif query.data == "start_delete_account":
        await show_delete_account_confirmation(query, context)
    elif query.data.startswith("select_wallet_for_bot_"):
        await handle_wallet_selection_for_bot(query, context)
    elif query.data == "cancel_bot_creation":
        await cancel_bot_creation(query, context)


async def profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle profile-related callbacks."""
    query = update.callback_query
    await query.answer()
    # Profile callbacks handled via start_callback -> start_manage_account
    pass


async def consent_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle consent/terms callbacks."""
    query = update.callback_query
    await query.answer()
    user = query.from_user

    if query.data.startswith("consent_"):
        response = query.data.replace("consent_", "")

        if response == "agree":
            # Show loading message
            await query.message.edit_text(
                "⏳ <b>Creating your account...</b>\n\n"
                "Setting up your wallets and trading environment.\n"
                "This may take a moment...",
                parse_mode="HTML",
            )
            
            # User agreed to terms
            user_data = {
                "telegram_id": user.id,
                "first_name": user.first_name,
                "last_name": user.last_name or "",
                "username": user.username or "",
                "language_code": user.language_code,
                "is_bot": user.is_bot,
            }
            result = api_client.register_user(user_data)

            if result and not result.get("error"):
                await register_user_and_show_main_menu(query, context)
            else:
                await query.message.edit_text(
                    "❌ Registration failed. Please try again with /start.",
                    parse_mode="HTML",
                )
        elif response == "disagree":
            await query.message.edit_text(
                f"You must agree to the Terms and Conditions to use Xtreamly.\n\n"
                f"If you change your mind, use /start to begin again.",
                parse_mode="HTML",
            )


# Wallet deletion callbacks removed - wallets cannot be deleted individually


async def bot_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle bot management callback queries - main router for bot actions."""
    query = update.callback_query
    await query.answer()
    try:
        logger.info(
            f"[bot_callback] data={getattr(update.callback_query, 'data', None)}"
        )
    except Exception:
        pass

    # Route to appropriate handler based on callback data
    if query.data.startswith("start_automated_trading_"):
        await start_automated_trading(query, context)
    elif query.data.startswith("activate_bot_"):
        await activate_bot(query, context)
    elif query.data.startswith("deactivate_bot_"):
        await deactivate_bot(query, context)
    elif query.data.startswith("delete_bot_"):
        await delete_bot(query, context)
    elif query.data.startswith("initialize_bot_"):
        await initialize_bot_from_bots_list(query, context)
    elif query.data.startswith("create_bot_for_wallet_"):
        wallet_id = query.data.replace("create_bot_for_wallet_", "")
        await create_bot_for_specific_wallet(query, context, wallet_id)
    elif query.data.startswith("new_bot_exchange_"):
        # Handle exchange selection for new bot
        await handle_new_bot_exchange_selection(query, context)
    elif query.data.startswith("new_bot_leverage_"):
        # Handle leverage selection for new bot
        await handle_new_bot_leverage_selection(query, context)
    elif query.data.startswith("view_private_key_"):
        # Extract wallet_id and show private key
        wallet_id = query.data.replace("view_private_key_", "")
        await show_private_key(query, context, wallet_id)
    elif query.data.startswith("view_wallet_info_"):
        # Extract wallet_id and show specific wallet info
        wallet_id = query.data.replace("view_wallet_info_", "")
        await show_single_wallet_info(query, context, wallet_id)
    elif query.data == "back_to_current_bot":
        # Get bot_id from context and show that bot
        bot_id = context.user_data.get("current_bot_id")
        if bot_id:
            await view_bot_detail(query, context, bot_id)
        else:
            # Fallback to bot list if no bot_id in context
            await show_bots_dashboard(query, context)
    elif query.data == "create_bot_from_callback":
        # Handle bot creation from callback button
        await create_bot_from_callback(query, context)
    elif query.data.startswith("select_wallet_for_bot_"):
        # Handle wallet selection for bot creation
        await handle_wallet_selection_for_bot(query, context)
    elif query.data == "cancel_bot_creation":
        await cancel_bot_creation(query, context)
    elif query.data == "create_bot_cancel":
        # Cancel bot creation
        context.user_data.clear()
        await query.message.edit_text(
            "❌ Bot creation cancelled.",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🏠 Main Menu", callback_data="start_over"
                        ),
                    ],
                ]
            ),
            parse_mode="HTML",
        )
    elif query.data == "confirm_delete_account":
        # Route to account deletion handler
        await confirm_delete_account(query, context)


async def handle_new_bot_exchange_selection(query, context):
    """Handle exchange selection for new bot creation"""
    user = query.from_user

    # Extract exchange from callback data (format: new_bot_exchange_gmx or new_bot_exchange_hyperliquid)
    parts = query.data.split("_")
    exchange = parts[3]  # gmx or hyperliquid

    # Get wallet_id from context (stored earlier)
    wallet_id = context.user_data.get("selected_wallet_id")
    if not wallet_id:
        await query.message.edit_text(
            "❌ Session expired. Please start again.",
            parse_mode="HTML",
        )
        return

    # Store selection
    context.user_data["new_bot_exchange"] = exchange
    context.user_data["new_bot_wallet_id"] = wallet_id

    # Show leverage selection
    keyboard = [
        [
            InlineKeyboardButton("1x", callback_data="new_bot_leverage_1"),
            InlineKeyboardButton("2x", callback_data="new_bot_leverage_2"),
        ],
        [
            InlineKeyboardButton(
                "✅ 4x (Recommended)", callback_data="new_bot_leverage_4"
            ),
        ],
        [
            InlineKeyboardButton("5x", callback_data="new_bot_leverage_5"),
            InlineKeyboardButton("10x", callback_data="new_bot_leverage_10"),
            InlineKeyboardButton("20x", callback_data="new_bot_leverage_20"),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="start_over"),
        ],
    ]

    await query.message.edit_text(
        f"🤖 <b>Create Trading Bot</b>\n\n"
        f"<b>Step 2 of 2: Select Leverage</b>\n\n"
        f"📊 Exchange: <b>{exchange.title()}</b>\n\n"
        f"Choose your leverage:\n\n"
        f"💡 <b>4x is recommended</b> for balanced risk/reward\n"
        f"⚠️ Higher leverage = Higher risk & reward",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


async def handle_new_bot_leverage_selection(query, context):
    """Handle leverage selection and create the bot"""
    user = query.from_user

    # Extract leverage from callback data (format: new_bot_leverage_5)
    parts = query.data.split("_")
    leverage = parts[3]  # The leverage value

    # Get wallet_id and exchange from context
    wallet_id = context.user_data.get("new_bot_wallet_id")
    exchange = context.user_data.get("new_bot_exchange", "gmx")

    if not wallet_id:
        await query.message.edit_text(
            "❌ Session expired. Please start again.",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]]
            ),
            parse_mode="HTML",
        )
        return

    # Show loading message by editing
    await query.message.edit_text(
        "⏳ <b>Creating bot...</b>\n\nPlease wait a moment.",
        parse_mode="HTML",
    )

    try:
        # Create the bot with selected settings
        bot_data = {
            "wallet_id": wallet_id,
            "exchange": exchange.lower(),
            "leverage": int(leverage),
            "position_size": 100,  # Default position size
        }
        result = api_client.create_bot(bot_data)

        if result and not result.get("error"):
            bot_id = result.get("bot_id")

            # Get wallet info for confirmation
            wallet_response = api_client.get_wallet_by_id(wallet_id)
            wallet_name = "Wallet"
            wallet_address = "N/A"
            if wallet_response and not wallet_response.get("error"):
                wallet_name = wallet_response.get("name", "Wallet")
                wallet_address = wallet_response.get("public_key", "N/A")

            # Clear context
            context.user_data.clear()

            # Create dashboard URLs based on exchange
            if exchange.lower() == "gmx":
                dashboard_url = f"https://app.gmx.io/#/accounts/{wallet_address}?network=arbitrum&v=2"
                coinglass_url = f"https://www.coinglass.com/gmx/{wallet_address}"
            else:  # hyperliquid
                dashboard_url = "https://app.hyperliquid.xyz/"
                coinglass_url = f"https://www.coinglass.com/hyperliquid/{wallet_address}"
            
            # Create Arbiscan link
            arbiscan_url = f"https://arbiscan.io/address/{wallet_address}"

            await query.message.edit_text(
                f"✅ <b>Bot Created Successfully!</b>\n\n"
                f"<b>📱 Your Wallet Info:</b>\n"
                f"📍 Address: <code>{wallet_address}</code>\n\n"
                f"<b>🤖 Bot Settings:</b>\n"
                f"🏢 Exchange: <b>{exchange.title()}</b>\n"
                f"⚡ Leverage: <b>{leverage}x</b>\n\n"
                f"<b>📋 Next Steps:</b>\n"
                f"1️⃣ Fund your wallet with <b>$100 USDC</b> + <b>ETH for gas</b>\n"
                f"2️⃣ Use <b>Arbitrum network</b> (not Ethereum mainnet)\n"
                f"3️⃣ Import wallet to MetaMask using private key (click Private Key button)\n"
                f"4️⃣ Click <b>\"Start Trading\"</b> button when funded\n\n"
                f"⚠️ Make sure you're using <b>Arbitrum network</b>!",
                reply_markup=InlineKeyboardMarkup(
                    [
                        [
                            InlineKeyboardButton(
                                "🚀 Start Trading",
                                callback_data=f"start_automated_trading_{bot_id}",
                            ),
                        ],
                        [
                            InlineKeyboardButton("📊 Dashboard", url=dashboard_url),
                            InlineKeyboardButton("📈 Coinglass", url=coinglass_url),
                        ],
                        [
                            InlineKeyboardButton("🔍 Arbiscan", url=arbiscan_url),
                            InlineKeyboardButton("🔑 Private Key", callback_data=f"view_private_key_{wallet_id}"),
                        ],
                        [
                            InlineKeyboardButton(
                                "🗑️ Remove Bot", callback_data=f"delete_bot_{bot_id}"
                            )
                        ],
                        [
                            InlineKeyboardButton(
                                "🏠 Main Menu", callback_data="start_over"
                            ),
                        ],
                    ]
                ),
                parse_mode="HTML",
            )
        else:
            error_msg = (
                result.get("detail", "Unknown error")
                if isinstance(result, dict)
                else "Unknown error"
            )
            await query.message.edit_text(
                f"❌ Failed to create bot.\n\nError: {error_msg}",
                reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]]
                ),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error creating bot: {e}", exc_info=True)
        await query.message.edit_text(
            "❌ An error occurred. Please try again later.",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]]
            ),
            parse_mode="HTML",
        )


# Wallet deletion selection removed - wallets cannot be deleted individually


async def show_delete_options(query, context):
    """Show delete options menu"""
    keyboard = [
        [
            InlineKeyboardButton("🗑️ Delete Bot", callback_data="start_delete_bot"),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="start_over"),
        ],
    ]

    await query.message.edit_text(
        "What would you like to delete?",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


async def show_delete_bot_selection(query, context):
    """Show bot selection for deletion"""
    user = query.from_user

    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.edit_text(
            "❌ Unable to retrieve user information.",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]]
            ),
            parse_mode="HTML",
        )
        return

    user_uuid = str(user_data.get("user_id"))
    bots_response = api_client.get_user_bots(user_uuid)

    if (
        not bots_response
        or not isinstance(bots_response, list)
        or len(bots_response) == 0
    ):
        await query.message.edit_text(
            "❌ You don't have any bots to delete.",
            reply_markup=InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
                ]
            ),
            parse_mode="HTML",
        )
        return

    keyboard = []
    for bot in bots_response:
        bot_id = bot.get("bot_id")
        wallet_id = bot.get("wallet_id")

        # Get wallet name
        wallet_response = api_client.get_wallet_by_id(wallet_id)
        wallet_name = (
            wallet_response.get("name", "Unknown") if wallet_response else "Unknown"
        )

        keyboard.append(
            [
                InlineKeyboardButton(
                    f"🗑️ Bot for {wallet_name}", callback_data=f"delete_bot_{bot_id}"
                )
            ]
        )

    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="start_over")])

    await query.message.edit_text(
        f"🤖 <b>Delete Bot</b>\n\nSelect a bot to delete:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


# Wallet creation functions removed - wallets are auto-created on signup


async def register_user_and_show_main_menu(query, context):
    """Register user and show main menu"""
    user = query.from_user

    keyboard = [
        [
            InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
        ],
        [
            InlineKeyboardButton("⚙️ Settings", callback_data="show_other_commands"),
            InlineKeyboardButton("🆘 Support", callback_data="show_support"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    welcome_message = f"""✅ <b>Welcome to Xtreamly, {user.first_name}!</b>

🎉 <b>Your account is ready!</b>

<b>What we've set up for you:</b>
• <b>2 secure wallets</b> created automatically
• Full control with private key access
• Ready for MetaMask import
• Arbitrum network compatible

<b>🤖 Your xTrader Dashboard</b>

<b>What you can do:</b>
• Create up to <b>2 automated trading bots</b>
• Trade ETH perpetuals on GMX and HyperLiquid
• Customize leverage (1x-20x) for your strategy
• Monitor real-time performance via dashboard
• Manage secure wallets and private keys

<b>🚀 Ready to start trading?</b>
Click "Create Bot" below to set up your first xTrader bot!

Need help? Click "Support" anytime."""

    await query.message.edit_text(
        welcome_message, reply_markup=reply_markup, parse_mode="HTML"
    )


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle errors"""
    logger.error(
        f"Update {update} caused error {context.error}", exc_info=context.error
    )


async def fallback_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Fallback for unhandled callbacks"""
    query = update.callback_query
    await query.answer()

    await query.message.edit_text(
        "❌ Action not recognized. Please use /start to return to the main menu.",
        parse_mode="HTML",
    )


async def handle_wallet_selection_for_bot(query, context):
    """Handle wallet selection when creating a bot"""
    try:
        # Extract wallet index from callback data
        wallet_index = int(query.data.split("_")[-1])
        wallet_mapping = context.user_data.get("available_wallets_for_bot", {})

        if wallet_index in wallet_mapping:
            selected_wallet = wallet_mapping[wallet_index]
            wallet_id = selected_wallet.get("wallet_id")

            # Create bot for this wallet
            await create_bot_for_specific_wallet(query, context, wallet_id)
        else:
            await query.message.edit_text(
                "❌ Wallet selection error. Please try again.",
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error in wallet selection: {e}", exc_info=True)
        await query.message.edit_text(
            "❌ An error occurred. Please try again.",
            parse_mode="HTML",
        )


async def cancel_bot_creation(query, context):
    """Cancel bot creation process"""
    context.user_data.clear()
    await query.message.edit_text(
        "❌ Bot creation cancelled.",
        reply_markup=InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]
        ),
        parse_mode="HTML",
    )


async def show_wallet_selection_for_bot_callback(query, context):
    """Show wallet selection for bot creation"""
    user = query.from_user

    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.edit_text(
            "❌ Unable to retrieve user information.",
            parse_mode="HTML",
        )
        return

    user_uuid = str(user_data.get("user_id"))

    # Get user's wallets
    wallets_response = api_client.get_user_wallets(user_uuid)
    wallets = (
        wallets_response.get("wallets", [])
        if isinstance(wallets_response, dict)
        else wallets_response
    )

    if not wallets:
        await query.message.edit_text(
            f"❌ No wallets found.\n\n"
            f"<b>Note:</b> All users should have 2 wallets automatically created.\n"
            f"Please contact support if you see this message.",
            parse_mode="HTML",
        )
        return

    # Get user's bots to check which wallets are available
    bots_response = api_client.get_user_bots(user_uuid)
    assigned_wallet_ids = []
    if bots_response and isinstance(bots_response, list):
        assigned_wallet_ids = [bot.get("wallet_id") for bot in bots_response]

    # Filter available wallets
    available_wallets = [
        w for w in wallets if w.get("wallet_id") not in assigned_wallet_ids
    ]

    if not available_wallets:
        await query.message.edit_text(
            f"❌ All your wallets already have bots assigned.\n\n"
            f"Create a new wallet or remove a bot to create a new one.",
            parse_mode="HTML",
        )
        return

    # Store wallet mapping
    wallet_mapping = {}
    keyboard = []

    for i, wallet in enumerate(available_wallets):
        wallet_mapping[i] = wallet
        wallet_name = wallet.get("name", f"Wallet {i + 1}")
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"💼 {wallet_name}", callback_data=f"select_wallet_for_bot_{i}"
                )
            ]
        )

    context.user_data["available_wallets_for_bot"] = wallet_mapping

    keyboard.append(
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel_bot_creation")]
    )

    await query.message.edit_text(
        f"🤖 <b>Create Trading Bot</b>\n\nSelect a wallet for your bot:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


# Wallet deletion confirmation and execution removed - wallets cannot be deleted individually


async def show_other_commands_menu(query, context):
    """Show other commands submenu with all secondary options"""
    user = query.from_user

    keyboard = [
        [
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
        ],
        [
            InlineKeyboardButton(
                "👤 Account Settings", callback_data="start_manage_account"
            ),
        ],
        [
            InlineKeyboardButton("❓ Help", callback_data="show_help"),
            InlineKeyboardButton("🆘 Support & FAQ", callback_data="show_support"),
        ],
        [
            InlineKeyboardButton("📊 Status", callback_data="show_status"),
        ],
        [
            InlineKeyboardButton("🏠 Back to Main Menu", callback_data="start_over"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        f"⚙️ <b>Settings</b>\n\n{user.first_name}, choose an option below:",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def show_help_callback(query, context):
    """Show help information via callback"""
    help_text = """<b>Xtreamly Bot Commands:</b>

<b>Account Management:</b>
• /start - Initialize or return to main menu
• /profile - View your profile information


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
            InlineKeyboardButton("⚙️ Settings", callback_data="show_other_commands"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        help_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def show_status_callback(query, context):
    """Show API status via callback"""
    # Check API health
    api_healthy = api_client.health_check()

    if api_healthy:
        status_text = """🟢 <b>Bot Status: Online</b>

✅ API Connection: Connected
✅ Database: Available
✅ Bot Services: Operational

<b>System Information:</b>
• Environment: Development
• API Endpoint: Active
• Bot Version: 1.0.0

Everything is working normally!"""
    else:
        status_text = """🔴 <b>Bot Status: Issues Detected</b>

❌ API Connection: Failed
❌ Database: Unavailable

Please check the system status and try again later."""

    keyboard = [
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton("⚙️ Settings", callback_data="show_other_commands"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        status_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def show_support(query, context):
    """Show support and FAQ information"""
    support_text = """🆘 <b>Support & FAQ</b>

<b>📋 Frequently Asked Questions:</b>

<b>Q: How do I get wallets?</b>
A: <b>2 wallets are automatically created</b> for every user when they sign up. You don't need to create wallets manually. You can view wallet details when managing your bots.

<b>Q: Can I delete or create new wallets?</b>
A: No, wallets cannot be created or deleted manually. All users have exactly <b>2 wallets</b> that are automatically provided and permanently associated with their account.

<b>Q: How do I fund my wallet?</b>
A: Send <b>$100 USDC</b> + <b>ETH for gas fees</b> to your wallet address using <b>Arbitrum network</b>. You can view your wallet address when viewing your bots - each bot shows its wallet address.

<b>Q: How do I import my wallet to MetaMask?</b>
A: 1. Go to "My Bots" and select your bot
   2. Click "Private Key" button
   3. Copy your private key
   4. Open MetaMask → Import Account
   5. Paste your private key
   6. Make sure to select <b>Arbitrum network</b>

<b>Q: Why isn't my bot starting?</b>
A: Make sure your wallet has sufficient funds:
   • $100 USDC for trading
   • ETH for gas fees (~$5-10)
   • Both must be on Arbitrum network

<b>Q: How many bots can I create?</b>
A: Each account can have up to <b>2 active trading bots</b> (one per wallet).

<b>Q: Which exchanges are supported?</b>
A: Currently we support <b>GMX</b> and <b>HyperLiquid</b> for ETH perpetual trading.

<b>Q: Is my private key secure?</b>
A: Your private key is encrypted and stored securely. Never share it with anyone, including our support team.

<b>Q: What network should I use?</b>
A: Always use <b>Arbitrum network</b>, NOT Ethereum mainnet.

<b>💬 Need More Help?</b>
If your question isn't answered above, please contact our support team:

• Email: support@xtreamly.com
• Response time: Usually within 24 hours

<b>⚠️ Security Reminder:</b>
Our team will NEVER ask for your private keys or seed phrases."""

    keyboard = [
        [
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
        ],
        [
            InlineKeyboardButton("📊 Check Status", callback_data="show_status"),
        ],
        [
            InlineKeyboardButton("⚙️ Settings", callback_data="show_other_commands"),
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.edit_text(
        support_text, reply_markup=reply_markup, parse_mode="HTML"
    )
