"""Bot-related callback handlers."""

import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.api_client import api_client
from config import DASHBOARD_BASE_URL

logger = logging.getLogger(__name__)


async def show_bots_dashboard_impl(user, message):
    """Shared implementation for showing bots dashboard.
    
    Args:
        user: The telegram user object
        message: The message object to reply to
    """
    user_data = api_client.get_user(user.id)

    if not user_data or user_data.get("error"):
        await message.reply_text(
            f"❌ {user.first_name}, failed to retrieve your information.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None

    if not user_uuid:
        await message.reply_text(
            "❌ Unable to identify your account. Please try again.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return

    # Get all bots for this user
    bots_response = api_client.get_user_bots(user_uuid)

    # Check for actual errors (not empty list)
    if bots_response is None or (
        isinstance(bots_response, dict) and bots_response.get("error")
    ):
        await message.reply_text(
            f"❌ {user.first_name}, failed to retrieve your bots.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return

    bots = bots_response if isinstance(bots_response, list) else []

    if not bots or len(bots) == 0:
        keyboard = [
            [
                InlineKeyboardButton(
                    "🤖 Create Bot", callback_data="create_bot_from_callback"
                )
            ],
            [
                InlineKeyboardButton(
                    "💼 My Wallets", callback_data="start_wallets"
                ),
            ],
            [
                InlineKeyboardButton(
                    "🏠 Main Menu", callback_data="start_over"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await message.reply_text(
            f"🤖 <b>Your Trading Bots</b>\n\n"
            f"{user.first_name}, you don't have any bots yet.\n\n"
            f"<b>Create your first bot to start automated trading!</b>\n\n"
            f"ℹ️ <i>You can have up to 2 bots per account</i>",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Display each bot in a separate message
    for bot in bots:
        bot_id = bot.get("bot_id")
        wallet_id = bot.get("wallet_id")
        exchange = bot.get("exchange", "Unknown")
        leverage = bot.get("leverage", "N/A")
        bot_initialized = bot.get("is_initialized", False)
        bot_active = bot.get("is_active", False)

        # Get wallet info
        wallet_response = api_client.get_wallet_by_id(wallet_id)
        wallet_name = "Unknown Wallet"
        wallet_address = "N/A"

        if wallet_response and not wallet_response.get("error"):
            wallet_name = wallet_response.get("name") or "Wallet"
            wallet_address = wallet_response.get("public_key", "N/A")

        # Create dashboard URL
        dashboard_url = (
            f"{DASHBOARD_BASE_URL}?wallet={wallet_address}&exchange={exchange}"
        )

        # Determine status
        if not bot_initialized:
            # Bot needs initialization regardless of active status
            status_emoji = "🔧"
            status_text = "Setup Required"
            status_help = "⚠️ Bot needs initialization before it can trade"
            
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🔑 Initialize Bot",
                        callback_data=f"initialize_bot_{bot_id}",
                    )
                ],
                [
                    InlineKeyboardButton("🚀 Dashboard", url=dashboard_url),
                ],
                [
                    InlineKeyboardButton(
                        "🗑️ Remove Bot", callback_data=f"delete_bot_{bot_id}"
                    )
                ],
                [
                    InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                ],
            ]
        elif bot_initialized and not bot_active:
            status_emoji = "⏸️"
            status_text = "Ready to Start"
            status_help = "✓ Bot is initialized and ready to trade"
            
            keyboard = [
                [
                    InlineKeyboardButton(
                        "▶️ Start Bot", callback_data=f"activate_bot_{bot_id}"
                    )
                ],
                [
                    InlineKeyboardButton("🚀 Dashboard", url=dashboard_url),
                ],
                [
                    InlineKeyboardButton(
                        "🗑️ Remove Bot", callback_data=f"delete_bot_{bot_id}"
                    )
                ],
                [
                    InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                ],
            ]
        elif bot_initialized and bot_active:
            status_emoji = "🚀"
            status_text = "Active & Trading"
            status_help = "✓ Bot is actively trading"
            
            keyboard = [
                [
                    InlineKeyboardButton(
                        "⏸️ Stop Bot", callback_data=f"deactivate_bot_{bot_id}"
                    )
                ],
                [
                    InlineKeyboardButton("🚀 Dashboard", url=dashboard_url),
                ],
                [
                    InlineKeyboardButton(
                        "🗑️ Remove Bot", callback_data=f"delete_bot_{bot_id}"
                    )
                ],
                [
                    InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                ],
            ]
        else:
            # Fallback for any unexpected state
            status_emoji = "❓"
            status_text = "Unknown Status"
            status_help = "⚠️ Please contact support"
            
            keyboard = [
                [
                    InlineKeyboardButton("🚀 Dashboard", url=dashboard_url),
                ],
                [
                    InlineKeyboardButton(
                        "🗑️ Remove Bot", callback_data=f"delete_bot_{bot_id}"
                    )
                ],
                [
                    InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                    InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                ],
            ]

        bot_info = f"""🤖 <b>Bot for {wallet_name}</b>

{status_emoji} <b>Status:</b> {status_text}
{status_help}

<b>Configuration:</b>
🏢 Exchange: {exchange.title()}
⚡ Leverage: {leverage}x
📍 Wallet: <code>{wallet_address}</code>

💰 <b>Funding:</b>
• Network: <b>Arbitrum</b> (only send on Arbitrum)

• Import wallet to MetaMask using private key

ℹ️ <i>You can have up to <b>2 bots per account</b></i>
"""

        reply_markup = InlineKeyboardMarkup(keyboard)
        await message.reply_text(bot_info, reply_markup=reply_markup, parse_mode="HTML")


async def show_bots_dashboard(query, context):
    """Show bots dashboard - callback wrapper"""
    user = query.from_user
    await show_bots_dashboard_impl(user, query.message)


async def activate_bot(query, context):
    """Start a bot"""
    bot_id = query.data.replace("activate_bot_", "")
    user = query.from_user

    try:
        result = api_client.activate_bot(bot_id)
        if result and not result.get("error"):
            await query.message.reply_text(
                f"✅ Bot started successfully!\n\nYour bot is now actively trading. Monitor it via the Dashboard.",
                parse_mode="HTML",
            )
            # Refresh bots dashboard
            await show_bots_dashboard_impl(user, query.message)
        else:
            await query.message.reply_text(
                "❌ Failed to start bot. Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error starting bot: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred. Please try again later.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )


async def deactivate_bot(query, context):
    """Stop a bot"""
    bot_id = query.data.replace("deactivate_bot_", "")
    user = query.from_user

    try:
        result = api_client.deactivate_bot(bot_id)
        if result and not result.get("error"):
            await query.message.reply_text(
                f"✅ Bot stopped successfully!\n\nYour bot is no longer trading. You can start it again anytime.",
                parse_mode="HTML",
            )
            # Refresh bots dashboard
            await show_bots_dashboard_impl(user, query.message)
        else:
            await query.message.reply_text(
                "❌ Failed to stop bot. Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error stopping bot: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred. Please try again later.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )


async def delete_bot(query, context):
    """Delete/remove a bot"""
    bot_id = query.data.replace("delete_bot_", "")
    user = query.from_user

    try:
        result = api_client.delete_bot(bot_id)
        if result and not result.get("error"):
            await query.message.reply_text(
                f"✅ Bot removed successfully!\n\nThe bot has been deleted and the wallet is now available for a new bot.",
                parse_mode="HTML",
            )
            # Refresh bots dashboard
            await show_bots_dashboard_impl(user, query.message)
        else:
            await query.message.reply_text(
                "❌ Failed to remove bot. Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error deleting bot: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred. Please try again later.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )


async def initialize_bot_from_bots_list(query, context):
    """Initialize a bot with wallet keys"""
    bot_id = query.data.replace("initialize_bot_", "")
    user = query.from_user

    try:
        # Get bot details
        bot_data = api_client.get_bot_by_id(bot_id)
        if not bot_data or bot_data.get("error"):
            await query.message.reply_text(
                "❌ Unable to retrieve bot information. Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        wallet_id = bot_data.get("wallet_id")
        if not wallet_id:
            await query.message.reply_text(
                "❌ Bot is not assigned to a wallet.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        # Get user info to fetch keys
        user_data = api_client.get_user(user.id)
        if not user_data or user_data.get("error"):
            await query.message.reply_text(
                "❌ Unable to retrieve user information.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        user_uuid = str(user_data.get("user_id"))

        # Get wallet keys
        keys_response = api_client.get_user_keys(user_uuid)
        if not keys_response or keys_response.get("error"):
            await query.message.reply_text(
                "❌ Unable to retrieve wallet keys.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        # Find the wallet
        wallets = keys_response.get("wallets", [])
        wallet = None
        for w in wallets:
            if str(w.get("wallet_id")) == str(wallet_id):
                wallet = w
                break

        if not wallet:
            await query.message.reply_text(
                "❌ Wallet not found.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        private_key = wallet.get("private_key")
        if not private_key:
            await query.message.reply_text(
                "❌ Private key not available.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        # Send loading message
        loading_msg = await query.message.reply_text(
            "⏳ <b>Initializing bot...</b>\n\nPlease wait, this may take a moment.",
            parse_mode="HTML",
        )

        # Initialize the bot (API retrieves private key from backend)
        init_result = api_client.initialize_bot(bot_id)

        if init_result and not init_result.get("error"):
            # Get position size for funding info
            position_size = bot_data.get("position_size", 0)
            try:
                position_size_float = float(position_size)
                gas_estimate = 5  # Estimated gas fees in USDC
                total_needed = position_size_float + gas_estimate
                
                funding_text = (
                    f"⚠️ <b>Funding Required:</b>\n"
                    f"• Position Size: ${position_size_float:.2f} USDC\n"
                    f"• Gas Fees: ~${gas_estimate} USDC\n"
                    f"• <b>Total Needed: ${total_needed:.2f} USDC</b>\n"
                    f"• Network: <b>Arbitrum</b>\n"
                    f"• View wallet address in /wallets"
                )
            except (ValueError, TypeError):
                funding_text = (
                    f"⚠️ <b>Funding Required:</b>\n"
                    f"• Position Size: ${position_size} USDC + gas fees\n"
                    f"• Network: <b>Arbitrum</b>\n"
                    f"• View wallet address in /wallets"
                )
            
            await loading_msg.edit_text(
                f"✅ <b>Bot Initialized Successfully!</b>\n\n"
                f"Your bot is now ready to trade.\n\n"
                f"{funding_text}\n\n"
                f"ℹ️ You can have up to <b>2 wallets and 2 bots</b> per account.",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(
                            "▶️ Start Bot",
                            callback_data=f"activate_bot_{bot_id}",
                        )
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
            error_msg = init_result.get("detail", "Unknown error") if isinstance(init_result, dict) else "Unknown error"
            await loading_msg.edit_text(
                f"❌ Failed to initialize bot.\n\n"
                f"Error: {error_msg}\n\n"
                f"Please try again or contact support.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error initializing bot: {e}", exc_info=True)
        await loading_msg.edit_text(
            "❌ An error occurred while initializing the bot. Please try again later.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )


async def create_bot_for_specific_wallet(query, context, wallet_id):
    """Create a bot for a specific wallet directly (no wallet selection needed)"""
    user = query.from_user

    try:
        # Get user info
        user_data = api_client.get_user(user.id)
        if not user_data or user_data.get("error"):
            await query.message.reply_text(
                "❌ Unable to retrieve user information. Please try again later.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        user_uuid = str(user_data.get("user_id"))

        # Check if wallet already has a bot
        bots_response = api_client.get_user_bots(user_uuid)
        wallet_bots = []
        if bots_response and isinstance(bots_response, list):
            for bot in bots_response:
                if str(bot.get("wallet_id")) == str(wallet_id):
                    wallet_bots.append(bot)

        if wallet_bots:
            await query.message.reply_text(
                f"❌ This wallet already has a bot assigned.\n\n"
                f"Each wallet can only have one bot. Please use /bots to manage your existing bot.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        # Store wallet_id for later use
        context.user_data["selected_wallet_id"] = wallet_id
        
        # Prompt for exchange selection
        keyboard = [
            [
                InlineKeyboardButton("GMX", callback_data="new_bot_exchange_gmx"),
                InlineKeyboardButton("Hyperliquid", callback_data="new_bot_exchange_hyperliquid"),
            ],
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            ],
        ]
        
        await query.message.reply_text(
            f"🤖 <b>Create Trading Bot</b>\n\n"
            f"Select the exchange for your bot:\n\n"
            f"<b>GMX:</b> Decentralized perpetual exchange\n"
            f"<b>Hyperliquid:</b> High-performance perpetual DEX",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML",
        )

    except Exception as e:
        logger.error(f"Error creating bot for wallet: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred. Please try again later.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )


async def create_bot_from_callback(query, context):
    """Handle bot creation from callback button"""
    user = query.from_user
    logger.info(f"create_bot_from_callback called for user {user.id}")

    # Get user info
    user_data = api_client.get_user(user.id)
    logger.info(f"User data response: {user_data}")

    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            f"❌ {user.first_name}, failed to retrieve your information.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    logger.info(f"User UUID: {user_uuid}")

    # Get user's wallets
    wallets_response = api_client.get_user_wallets(user_uuid)
    logger.info(f"Wallets response: {wallets_response}")
    
    wallets = (
        wallets_response.get("wallets", [])
        if isinstance(wallets_response, dict)
        else wallets_response
    )
    logger.info(f"Parsed wallets: {wallets}")

    if not wallets:
        logger.info("No wallets found, sending error message")
        await query.message.reply_text(
            f"❌ {user.first_name}, you need a wallet first.\n\n"
            f"Use /create_wallet to create your wallet, then come back to create a bot.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ Create Wallet", callback_data="create_wallet")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return

    # Handle wallet selection for bot creation
    logger.info(f"Found {len(wallets)} wallets")
    if len(wallets) == 1:
        # Only one wallet, use it directly
        wallet_id = wallets[0].get("wallet_id")
        logger.info(f"Single wallet found, using wallet_id: {wallet_id}")
        await create_bot_for_specific_wallet(query, context, wallet_id)
    else:
        # Multiple wallets, show selection
        logger.info("Multiple wallets found, showing selection")
        from handlers.callbacks import show_wallet_selection_for_bot_callback
        await show_wallet_selection_for_bot_callback(query, context)

