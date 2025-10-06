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
from handlers.wallet_handlers import (
    show_wallets_dashboard,
    show_private_key
)
from handlers.bot_handlers import (
    show_bots_dashboard,
    activate_bot,
    deactivate_bot,
    delete_bot,
    initialize_bot_from_bots_list,
    create_bot_for_specific_wallet,
    create_bot_from_callback
)
from handlers.account_handlers import (
    show_account_management,
    show_delete_account_confirmation,
    confirm_delete_account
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
        # Show the main start dashboard
        keyboard = [
            [
                InlineKeyboardButton(
                    "➕ Create Wallet", callback_data="start_create_wallet"
                ),
                InlineKeyboardButton("🤖 Create Bot", callback_data="start_create_bot"),
            ],
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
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

• /help - See all available commands"""

        await query.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )

    elif query.data == "start_wallets":
        await show_wallets_dashboard(query, context)
    elif query.data == "start_bots":
        await show_bots_dashboard(query, context)
    elif query.data == "start_create_wallet":
        await create_wallet_from_callback(query, context)
    elif query.data == "create_wallet":
        await create_wallet_from_callback(query, context)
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
    elif query.data == "start_delete_wallet":
        await show_delete_wallet_selection(query, context)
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
                await query.message.reply_text(
                    "❌ Registration failed. Please try again with /start.",
                    parse_mode="HTML",
                )
        elif response == "disagree":
            await query.message.reply_text(
                f"You must agree to the Terms and Conditions to use Xtreamly.\n\n"
                f"If you change your mind, use /start to begin again.",
                parse_mode="HTML",
            )


async def delete_wallet_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle wallet deletion callbacks."""
    query = update.callback_query
    await query.answer()
    user = query.from_user

    if query.data.startswith("confirm_del_wallet_"):
        wallet_id = query.data.replace("confirm_del_wallet_", "")

        try:
            result = api_client.delete_wallet(wallet_id)

            if result and not result.get("error"):
                await query.message.reply_text(
                    f"✅ Wallet deleted successfully!\n\n"
                    f"The wallet and any associated bots have been removed from your account.",
                    reply_markup=InlineKeyboardMarkup([
                        [
                            InlineKeyboardButton(
                                "💼 My Wallets", callback_data="start_wallets"
                            ),
                            InlineKeyboardButton(
                                "🏠 Main Menu", callback_data="start_over"
                            ),
                        ],
                    ]),
                    parse_mode="HTML",
                )
            else:
                error_msg = result.get("detail", "Unknown error") if isinstance(result, dict) else "Unknown error"
                await query.message.reply_text(
                    f"❌ Failed to delete wallet.\n\nError: {error_msg}",
                    parse_mode="HTML",
                )
        except Exception as e:
            logger.error(f"Error deleting wallet: {e}", exc_info=True)
            await query.message.reply_text(
                "❌ An error occurred. Please try again later.",
                parse_mode="HTML",
            )

    elif query.data == "delete_wallet_cancel":
        await query.message.reply_text(
            "❌ Wallet deletion cancelled.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                ],
            ]),
            parse_mode="HTML",
        )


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
    if query.data.startswith("activate_bot_"):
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
    elif query.data.startswith("confirm_delete_wallet_"):
        # Handle wallet deletion with confirmation
        wallet_id = query.data.replace("confirm_delete_wallet_", "")
        await confirm_wallet_deletion(query, context, wallet_id)
    elif query.data.startswith("execute_delete_wallet_"):
        # Execute the wallet deletion
        wallet_id = query.data.replace("execute_delete_wallet_", "")
        await execute_wallet_deletion(query, context, wallet_id)
    elif query.data == "create_wallet":
        # Handle wallet creation
        await create_wallet_from_callback(query, context)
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
        await query.message.reply_text(
            "❌ Bot creation cancelled.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                ],
            ]),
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
        await query.message.reply_text(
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
            InlineKeyboardButton("✅ 4x (Recommended)", callback_data="new_bot_leverage_4"),
        ],
        [
            InlineKeyboardButton("5x", callback_data="new_bot_leverage_5"),
            InlineKeyboardButton("10x", callback_data="new_bot_leverage_10"),
            InlineKeyboardButton("20x", callback_data="new_bot_leverage_20"),
        ],
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
        ],
    ]
    
    await query.message.reply_text(
        f"🤖 <b>Create Trading Bot</b>\n\n"
        f"Exchange: <b>{exchange.title()}</b>\n\n"
        f"Select leverage (Default: 4x):\n\n"
        f"⚠️ <b>Higher leverage = Higher risk</b>\n"
        f"4x is recommended for balanced risk/reward.",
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
        await query.message.reply_text(
            "❌ Session expired. Please start again.",
            parse_mode="HTML",
        )
        return
    
    # Send loading message
    loading_msg = await query.message.reply_text(
        "⏳ <b>Creating bot...</b>\n\nPlease wait a moment.",
        parse_mode="HTML",
    )
    
    try:
        # Create the bot with selected settings
        bot_data = {
            "wallet_id": wallet_id,
            "exchange": exchange.lower(),
            "leverage": int(leverage),
            "position_size": 100  # Default position size
        }
        result = api_client.create_bot(bot_data)
        
        if result and not result.get("error"):
            bot_id = result.get("bot_id")
            
            # Clear context
            context.user_data.clear()
            
            # Get dashboard URL
            wallet_response = api_client.get_wallet_by_id(wallet_id)
            wallet_address = wallet_response.get("public_key", "N/A") if wallet_response else "N/A"
            dashboard_url = f"{DASHBOARD_BASE_URL}?wallet={wallet_address}&exchange={exchange}"
            
            await loading_msg.edit_text(
                f"✅ <b>Bot Created Successfully!</b>\n\n"
                f"🏢 Exchange: {exchange.title()}\n"
                f"⚡ Leverage: {leverage}x\n"
                f"💰 Position Size: $100 USDC\n"
                f"🌐 Network: <b>Arbitrum</b>\n\n"
                f"<b>Next Steps:</b>\n"
                f"1. Initialize your bot to connect it to your wallet\n"
                f"2. Fund your wallet with ~$105 USDC on Arbitrum\n"
                f"3. Start trading!\n\n"
                f"ℹ️ <i>You can have up to 2 bots per account</i>",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(
                            "🔑 Initialize Bot",
                            callback_data=f"initialize_bot_{bot_id}",
                        ),
                    ],
                    [
                        InlineKeyboardButton("🚀 Dashboard", url=dashboard_url),
                    ],
                    [
                        InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                        InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
                    ],
                    [
                        InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                    ],
                ]),
                parse_mode="HTML",
            )
        else:
            error_msg = result.get("detail", "Unknown error") if isinstance(result, dict) else "Unknown error"
            await loading_msg.edit_text(
                f"❌ Failed to create bot.\n\nError: {error_msg}",
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error creating bot: {e}", exc_info=True)
        await loading_msg.edit_text(
            "❌ An error occurred. Please try again later.",
            parse_mode="HTML",
        )


async def show_delete_wallet_selection(query, context):
    """Show wallet selection for deletion"""
    user = query.from_user
    
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            "❌ Unable to retrieve user information.",
            parse_mode="HTML",
        )
        return
    
    user_uuid = str(user_data.get("user_id"))
    wallets_response = api_client.get_user_wallets(user_uuid)
    
    wallets = (
        wallets_response.get("wallets", [])
        if isinstance(wallets_response, dict)
        else wallets_response
    )
    
    if not wallets:
        await query.message.reply_text(
            "❌ You don't have any wallets to delete.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]),
            parse_mode="HTML",
        )
        return
    
    keyboard = []
    for wallet in wallets:
        wallet_id = wallet.get("wallet_id")
        wallet_name = wallet.get("name", "Wallet")
        keyboard.append([
            InlineKeyboardButton(
                f"🗑️ {wallet_name}",
                callback_data=f"confirm_del_wallet_{wallet_id}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="delete_wallet_cancel")])
    
    await query.message.reply_text(
        f"💼 <b>Delete Wallet</b>\n\n"
        f"Select a wallet to delete:\n\n"
        f"⚠️ <b>Warning:</b> This will also delete any bots assigned to the wallet.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


async def show_delete_options(query, context):
    """Show delete options menu"""
    keyboard = [
        [
            InlineKeyboardButton("🗑️ Delete Wallet", callback_data="start_delete_wallet"),
        ],
        [
            InlineKeyboardButton("🗑️ Delete Bot", callback_data="start_delete_bot"),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="start_over"),
        ],
    ]
    
    await query.message.reply_text(
        "What would you like to delete?",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


async def show_delete_bot_selection(query, context):
    """Show bot selection for deletion"""
    user = query.from_user
    
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            "❌ Unable to retrieve user information.",
            parse_mode="HTML",
        )
        return
    
    user_uuid = str(user_data.get("user_id"))
    bots_response = api_client.get_user_bots(user_uuid)
    
    if not bots_response or not isinstance(bots_response, list):
        await query.message.reply_text(
            "❌ You don't have any bots to delete.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]),
            parse_mode="HTML",
        )
        return
    
    keyboard = []
    for bot in bots_response:
        bot_id = bot.get("bot_id")
        wallet_id = bot.get("wallet_id")
        
        # Get wallet name
        wallet_response = api_client.get_wallet_by_id(wallet_id)
        wallet_name = wallet_response.get("name", "Unknown") if wallet_response else "Unknown"
        
        keyboard.append([
            InlineKeyboardButton(
                f"🗑️ Bot for {wallet_name}",
                callback_data=f"delete_bot_{bot_id}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="start_over")])
    
    await query.message.reply_text(
        f"🤖 <b>Delete Bot</b>\n\n"
        f"Select a bot to delete:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


async def create_wallet_impl(user, message, is_from_command=False):
    """Shared implementation for creating a wallet"""
    # Send loading message
    loading_msg = await message.reply_text(
        "⏳ <b>Creating wallet...</b>\n\nPlease wait a moment.",
        parse_mode="HTML",
    )
    
    try:
        # First get the user to retrieve their user_id
        user_data = api_client.get_user(user.id)
        if not user_data or user_data.get("error"):
            await loading_msg.edit_text(
                "❌ Unable to retrieve your user information. Please try again.",
                parse_mode="HTML",
            )
            return
        
        user_uuid = str(user_data.get("user_id"))
        wallet_data = {
            "user_id": user_uuid
        }
        result = api_client.create_wallet(wallet_data)

        if result and not result.get("error"):
            wallet_name = result.get("name", "Wallet")
            public_key = result.get("public_key")
            private_key = result.get("private_key")

            success_text = f"""✅ <b>Wallet Created Successfully!</b>

💼 <b>Name:</b> {wallet_name}
🆔 <b>Address:</b> <code>{str(public_key)}</code>
🔑 <b>Private Key:</b> <code>{str(private_key)}</code>

⚠️ <b>Important:</b>
• Network: <b>Arbitrum</b> (only send funds on Arbitrum)
• Import to MetaMask using the private key
• NEVER share your private key with anyone

ℹ️ You can have up to <b>2 wallets and 2 bots</b> per account."""

            keyboard = [
                [
                    InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                    InlineKeyboardButton("🤖 Create Bot", callback_data="start_create_bot"),
                ],
                [
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                ],
            ]

            await loading_msg.edit_text(
                success_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML",
            )
        else:
            error_msg = result.get("detail", "Unknown error") if isinstance(result, dict) else "Unknown error"
            await loading_msg.edit_text(
                f"❌ <b>Wallet Creation Failed</b>\n\n{error_msg}",
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error creating wallet: {e}", exc_info=True)
        await loading_msg.edit_text(
            "❌ An error occurred. Please try again later.",
            parse_mode="HTML",
        )


async def create_wallet_from_callback(query, context):
    """Create wallet from callback - wrapper"""
    user = query.from_user
    await create_wallet_impl(user, query.message, is_from_command=False)


async def register_user_and_show_main_menu(query, context):
    """Register user and show main menu"""
    user = query.from_user

    keyboard = [
        [
            InlineKeyboardButton("➕ Create Wallet", callback_data="start_create_wallet"),
            InlineKeyboardButton("🤖 Create Bot", callback_data="start_create_bot"),
        ],
        [
            InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
            InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
        ],
        [
            InlineKeyboardButton("👤 Account Settings", callback_data="start_manage_account"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    welcome_message = f"""✅ Welcome to Xtreamly, {user.first_name}!

🎉 Your account has been created successfully!

<b>Get Started:</b>
1. Create a wallet to store your funds
2. Create a trading bot to automate your trades
3. Fund your wallet with USDC on Arbitrum network

<b>Quick Actions:</b>
• Create your first wallet
• Set up a trading bot
• View account settings

• /help - See all available commands"""

    await query.message.reply_text(
        welcome_message, reply_markup=reply_markup, parse_mode="HTML"
    )


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle errors"""
    logger.error(f"Update {update} caused error {context.error}", exc_info=context.error)


async def fallback_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Fallback for unhandled callbacks"""
    query = update.callback_query
    await query.answer()
    
    await query.message.reply_text(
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
            await query.message.reply_text(
                "❌ Wallet selection error. Please try again.",
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error in wallet selection: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred. Please try again.",
            parse_mode="HTML",
        )


async def cancel_bot_creation(query, context):
    """Cancel bot creation process"""
    context.user_data.clear()
    await query.message.reply_text(
        "❌ Bot creation cancelled.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
        ]),
        parse_mode="HTML",
    )


async def show_wallet_selection_for_bot_callback(query, context):
    """Show wallet selection for bot creation"""
    user = query.from_user
    
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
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
        await query.message.reply_text(
            f"❌ You need a wallet first.\n\nUse /create_wallet to create one.",
            parse_mode="HTML",
        )
        return
    
    # Get user's bots to check which wallets are available
    bots_response = api_client.get_user_bots(user_uuid)
    assigned_wallet_ids = []
    if bots_response and isinstance(bots_response, list):
        assigned_wallet_ids = [bot.get("wallet_id") for bot in bots_response]
    
    # Filter available wallets
    available_wallets = [w for w in wallets if w.get("wallet_id") not in assigned_wallet_ids]
    
    if not available_wallets:
        await query.message.reply_text(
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
        wallet_name = wallet.get("name", f"Wallet {i+1}")
        keyboard.append([
            InlineKeyboardButton(
                f"💼 {wallet_name}",
                callback_data=f"select_wallet_for_bot_{i}"
            )
        ])
    
    context.user_data["available_wallets_for_bot"] = wallet_mapping
    
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel_bot_creation")])
    
    await query.message.reply_text(
        f"🤖 <b>Create Trading Bot</b>\n\n"
        f"Select a wallet for your bot:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML",
    )


async def confirm_wallet_deletion(query, context, wallet_id):
    """Show confirmation dialog for wallet deletion"""
    try:
        # Get wallet info to show in confirmation
        wallet_response = api_client.get_wallet_by_id(wallet_id)
        wallet_name = "this wallet"
        if wallet_response and not wallet_response.get("error"):
            wallet_name = wallet_response.get("name") or "this wallet"
        
        keyboard = [
            [
                InlineKeyboardButton(
                    "✅ Yes, Delete Wallet",
                    callback_data=f"execute_delete_wallet_{wallet_id}",
                )
            ],
            [
                InlineKeyboardButton("❌ Cancel", callback_data="start_wallets")
            ],
        ]
        
        await query.message.reply_text(
            f"⚠️ <b>Delete Wallet</b>\n\n"
            f"Are you sure you want to delete <b>{wallet_name}</b>?\n\n"
            f"<b>This action will:</b>\n"
            f"• Delete the wallet permanently\n"
            f"• Delete any bot associated with this wallet\n"
            f"• Cannot be undone\n\n"
            f"⚠️ <b>Warning:</b> Make sure you have backed up your private key!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Error showing wallet deletion confirmation: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred. Please try again.",
            parse_mode="HTML",
        )


async def execute_wallet_deletion(query, context, wallet_id):
    """Execute the wallet deletion"""
    try:
        result = api_client.delete_wallet(wallet_id)
        
        if result and not result.get("error"):
            await query.message.reply_text(
                f"✅ <b>Wallet Deleted</b>\n\n"
                f"The wallet has been successfully deleted.\n\n"
                f"You can create a new wallet anytime using /create_wallet",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
                ]),
                parse_mode="HTML",
            )
        else:
            error_msg = result.get("detail", "Unknown error") if isinstance(result, dict) else "Unknown error"
            await query.message.reply_text(
                f"❌ Failed to delete wallet.\n\n"
                f"Error: {error_msg}\n\n"
                f"Please try again or contact support.",
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error deleting wallet: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred while deleting the wallet. Please try again.",
            parse_mode="HTML",
        )

