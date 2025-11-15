"""Bot-related callback handlers."""

import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.api_client import api_client
from config import DASHBOARD_BASE_URL

logger = logging.getLogger(__name__)


async def show_bots_dashboard_impl(user, message, is_from_callback=True):
    """Shared implementation for showing bots dashboard.
    
    Args:
        user: The telegram user object
        message: The message object to reply to
        is_from_callback: True if called from callback (edit), False if from command (reply)
    """
    # Helper function to send or edit based on source
    async def send_message(text, reply_markup=None, parse_mode="HTML"):
        if is_from_callback:
            await message.edit_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
        else:
            await message.reply_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
    user_data = api_client.get_user(user.id)

    if not user_data or user_data.get("error"):
        await send_message(
            f"❌ {user.first_name}, failed to retrieve your information.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ])
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None

    if not user_uuid:
        await send_message(
            "❌ Unable to identify your account. Please try again.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ])
        )
        return

    # Get all bots for this user
    bots_response = api_client.get_user_bots(user_uuid)

    # Check for actual errors (not empty list)
    if bots_response is None or (
        isinstance(bots_response, dict) and bots_response.get("error")
    ):
        await send_message(
            f"❌ {user.first_name}, failed to retrieve your bots.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ])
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
                    "🏠 Main Menu", callback_data="start_over"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await send_message(
            f"🤖 <b>Your Trading Bots</b>\n\n"
            f"{user.first_name}, you don't have any bots yet.\n\n"
            f"<b>Create your first bot to Start Trading Now!!</b>\n\n"
            f"ℹ️ <i>You can have 1 bot per account</i>",
            reply_markup=reply_markup
        )
        return

    # Display each bot - edit first message, send new ones for additional bots
    for idx, bot in enumerate(bots):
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

        # Create dashboard URL for Hyperliquid
        dashboard_url = "https://app.hyperliquid.xyz/"
        coinglass_url = f"https://www.coinglass.com/hyperliquid/{wallet_address}"

        # Create Arbiscan link
        arbiscan_url = f"https://arbiscan.io/address/{wallet_address}"
        
        # Simplified display with single button based on bot state
        if not bot_initialized or not bot_active:
            # Bot needs to be started (will handle initialization automatically)
            bot_info = f"""🤖 <b>{wallet_name} Trading Bot</b>

<b>Bot Configuration:</b>
🏢 Exchange: <b>{exchange.title()}</b>
⚡ Leverage: <b>{leverage}x</b>

<b>💼 Wallet Info:</b>
📍 Address: <code>{wallet_address}</code>

💰 <b>Before Starting:</b>
Fund your wallet with <b>$100 USDC</b> + <b>ETH for gas</b> on <b>Arbitrum network</b>.

ℹ️ The bot will be automatically initialized when you start trading."""
            
            keyboard = [
                [
                    InlineKeyboardButton(
                        "🚀 Start Trading",
                        callback_data=f"start_automated_trading_{bot_id}",
                    )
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
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]
        else:
            # Bot is active and trading
            bot_info = f"""🤖 <b>{wallet_name} Trading Bot</b>

✅ <b>Status:</b> Active & Trading

<b>Bot Configuration:</b>
🏢 Exchange: <b>{exchange.title()}</b>
⚡ Leverage: <b>{leverage}x</b>

<b>💼 Wallet Info:</b>
📍 Address: <code>{wallet_address}</code>

🚀 Monitor your bot performance on the dashboard."""
            
            keyboard = [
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
                        "⏸️ Stop Trading", callback_data=f"deactivate_bot_{bot_id}"
                    ),
                ],
                [
                    InlineKeyboardButton(
                        "🗑️ Remove Bot", callback_data=f"delete_bot_{bot_id}"
                    )
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        # Edit the first message, send new ones for additional bots
        if idx == 0 and is_from_callback:
            await message.edit_text(bot_info, reply_markup=reply_markup, parse_mode="HTML")
        else:
            await message.reply_text(bot_info, reply_markup=reply_markup, parse_mode="HTML")


async def show_bots_dashboard(query, context):
    """Show bots dashboard - callback wrapper"""
    user = query.from_user
    await show_bots_dashboard_impl(user, query.message, is_from_callback=True)


async def view_bot_detail(query, context, bot_id):
    """Show details for a specific bot by editing the message"""
    user = query.from_user
    
    # Get user data
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.edit_text(
            f"❌ {user.first_name}, failed to retrieve your information.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return
    
    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    
    # Get all bots for this user
    bots_response = api_client.get_user_bots(user_uuid)
    bots = bots_response if isinstance(bots_response, list) else []
    
    # Find the specific bot
    bot = None
    for b in bots:
        if str(b.get("bot_id")) == str(bot_id):
            bot = b
            break
    
    if not bot:
        await query.message.edit_text(
            "❌ Bot not found.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return
    
    # Get bot details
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
    
    # Create dashboard URLs for Hyperliquid
    dashboard_url = "https://app.hyperliquid.xyz/"
    coinglass_url = f"https://www.coinglass.com/hyperliquid/{wallet_address}"
    
    # Create Arbiscan link
    arbiscan_url = f"https://arbiscan.io/address/{wallet_address}"
    
    # Display based on bot state
    if not bot_initialized or not bot_active:
        # Bot needs to be started
        bot_info = f"""🤖 <b>{wallet_name} Trading Bot</b>

<b>Bot Configuration:</b>
🏢 Exchange: <b>{exchange.title()}</b>
⚡ Leverage: <b>{leverage}x</b>

<b>💼 Wallet Info:</b>
📍 Address: <code>{wallet_address}</code>

💰 <b>Before Starting:</b>
Fund your wallet with <b>$100 USDC</b> + <b>ETH for gas</b> on <b>Arbitrum network</b>.

ℹ️ The bot will be automatically initialized when you start trading."""
        
        keyboard = [
            [
                InlineKeyboardButton(
                    "🚀 Start Trading",
                    callback_data=f"start_automated_trading_{bot_id}",
                )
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
            [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
        ]
    else:
        # Bot is active and trading
        bot_info = f"""🤖 <b>{wallet_name} Trading Bot</b>

✅ <b>Status:</b> Active & Trading

<b>Bot Configuration:</b>
🏢 Exchange: <b>{exchange.title()}</b>
⚡ Leverage: <b>{leverage}x</b>

<b>💼 Wallet Info:</b>
📍 Address: <code>{wallet_address}</code>

🚀 Monitor your bot performance on the dashboard."""
        
        keyboard = [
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
                    "⏸️ Stop Trading", callback_data=f"deactivate_bot_{bot_id}"
                ),
            ],
            [
                InlineKeyboardButton(
                    "🗑️ Remove Bot", callback_data=f"delete_bot_{bot_id}"
                )
            ],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
        ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.edit_text(bot_info, reply_markup=reply_markup, parse_mode="HTML")


async def start_automated_trading(query, context):
    """Start Trading Now! - handles initialization and activation in one step"""
    bot_id = query.data.replace("start_automated_trading_", "")
    user = query.from_user
    
    # Store bot_id in context for back navigation
    context.user_data["current_bot_id"] = str(bot_id)
    
    try:
        # Get bot details
        bot_data = api_client.get_bot_by_id(bot_id)
        if not bot_data or bot_data.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve bot information. Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return
        
        bot_initialized = bot_data.get("is_initialized", False)
        bot_active = bot_data.get("is_active", False)
        
        # Send loading message
        loading_msg = await query.message.edit_text(
            "⏳ <b>Starting your bot...</b>\n\nPlease wait a moment.",
            parse_mode="HTML",
        )
        
        # Step 1: Initialize if not already initialized
        if not bot_initialized:
            logger.info(f"Bot {bot_id} not initialized, initializing first...")
            init_result = api_client.initialize_bot(bot_id)
            
            if not init_result or init_result.get("error"):
                error_msg = init_result.get("detail", "Unknown error") if isinstance(init_result, dict) else "Unknown error"
                await loading_msg.edit_text(
                    f"❌ Failed to initialize bot.\n\n"
                    f"Error: {error_msg}\n\n"
                    f"Please ensure your wallet is funded and try again.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                        [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                    ]),
                    parse_mode="HTML",
                )
                return
            
            logger.info(f"Bot {bot_id} initialized successfully")
        
        # Step 2: Activate the bot if not already active
        if not bot_active:
            logger.info(f"Activating bot {bot_id}...")
            activate_result = api_client.activate_bot(bot_id)
            
            if not activate_result or activate_result.get("error"):
                await loading_msg.edit_text(
                    "❌ Bot initialized but failed to start trading.\n\n"
                    "Please try again.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                        [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                    ]),
                    parse_mode="HTML",
                )
                return
        
        # Success!
        await loading_msg.edit_text(
            f"✅ <b>Bot Started Successfully!</b>\n\n"
            f"Your bot is now trading automatically.\n\n"
            f"Monitor performance and manage your bot anytime.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        
    except Exception as e:
        logger.error(f"Error starting automated trading: {e}", exc_info=True)
        await query.message.edit_text(
            "❌ An error occurred. Please try again later.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )


async def activate_bot(query, context):
    """Start a bot"""
    bot_id = query.data.replace("activate_bot_", "")
    user = query.from_user
    
    # Store bot_id in context for back navigation
    context.user_data["current_bot_id"] = str(bot_id)

    try:
        # Show loading state by editing the message
        await query.message.edit_text(
            "⏳ <b>Starting your bot...</b>\n\nPlease wait a moment.",
            parse_mode="HTML",
        )
        
        result = api_client.activate_bot(bot_id)
        if result and not result.get("error"):
            await query.message.edit_text(
                f"<b>Bot Started Successfully!</b>\n\n"
                f"Your bot is now actively trading.\n\n"
                f"Monitor it via the Dashboard.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
        else:
            await query.message.edit_text(
                "❌ <b>Failed to Start Bot</b>\n\n"
                "Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error starting bot: {e}", exc_info=True)
        try:
            await query.message.edit_text(
                "❌ An error occurred. Please try again later.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
        except:
            pass


async def deactivate_bot(query, context):
    """Stop a bot - calls API to deactivate"""
    bot_id = query.data.replace("deactivate_bot_", "")
    user = query.from_user
    
    # Store bot_id in context for back navigation
    context.user_data["current_bot_id"] = str(bot_id)

    try:
        # Show loading state by editing the message
        await query.message.edit_text(
            "⏳ <b>Stopping your bot...</b>\n\nPlease wait a moment.",
            parse_mode="HTML",
        )
        
        # Call API to deactivate the bot
        result = api_client.deactivate_bot(bot_id)
        if result and not result.get("error"):
            await query.message.edit_text(
                f"<b>Bot Stopped Successfully!</b>\n\n"
                f"Your bot is no longer trading.\n\n"
                f"You can start it again anytime.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
        else:
            await query.message.edit_text(
                "❌ <b>Failed to Stop Bot</b>\n\n"
                "Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error stopping bot: {e}", exc_info=True)
        try:
            await query.message.edit_text(
                "❌ An error occurred. Please try again later.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
        except:
            pass


async def delete_bot(query, context):
    """Delete/remove a bot"""
    bot_id = query.data.replace("delete_bot_", "")
    user = query.from_user
    
    # Store bot_id in context for back navigation (in case of error)
    context.user_data["current_bot_id"] = str(bot_id)

    try:
        # Show loading state by editing the message
        await query.message.edit_text(
            "⏳ <b>Removing your bot...</b>\n\nPlease wait a moment.",
            parse_mode="HTML",
        )
        
        result = api_client.delete_bot(bot_id)
        if result and not result.get("error"):
            # Clear context since bot is deleted
            context.user_data.pop("current_bot_id", None)
            
            await query.message.edit_text(
                f"<b>Bot Removed Successfully!</b>\n\n"
                f"The bot has been deleted and the wallet is now available for a new bot.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("➕ Create New Bot", callback_data="start_create_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
        else:
            await query.message.edit_text(
                "❌ <b>Failed to Remove Bot</b>\n\n"
                "Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error deleting bot: {e}", exc_info=True)
        try:
            await query.message.edit_text(
                "❌ An error occurred. Please try again later.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
        except:
            pass


async def initialize_bot_from_bots_list(query, context):
    """Initialize a bot with wallet keys"""
    bot_id = query.data.replace("initialize_bot_", "")
    user = query.from_user
    
    # Store bot_id in context for back navigation
    context.user_data["current_bot_id"] = str(bot_id)

    try:
        # Get bot details
        bot_data = api_client.get_bot_by_id(bot_id)
        if not bot_data or bot_data.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve bot information. Please try again.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        wallet_id = bot_data.get("wallet_id")
        if not wallet_id:
            await query.message.edit_text(
                "❌ Bot is not assigned to a wallet.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        # Get user info to fetch keys
        user_data = api_client.get_user(user.id)
        if not user_data or user_data.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve user information.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        user_uuid = str(user_data.get("user_id"))

        # Get wallet keys
        keys_response = api_client.get_user_keys(user_uuid)
        if not keys_response or keys_response.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve wallet keys.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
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
            await query.message.edit_text(
                "❌ Wallet not found.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        private_key = wallet.get("private_key")
        if not private_key:
            await query.message.edit_text(
                "❌ Private key not available.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        # Send loading message
        loading_msg = await query.message.edit_text(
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
                )
            except (ValueError, TypeError):
                funding_text = (
                    f"⚠️ <b>Funding Required:</b>\n"
                    f"• Position Size: ${position_size} USDC + gas fees\n"
                    f"• Network: <b>Arbitrum</b>\n"
                )
            
            await loading_msg.edit_text(
                f"✅ <b>Bot Initialized Successfully!</b>\n\n"
                f"Your bot is now ready to trade.\n\n"
                f"{funding_text}\n\n"
                f"ℹ️ You can have <b>1 wallet and 1 bot</b> per account.",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(
                            "🚀 Start Trading",
                            callback_data=f"activate_bot_{bot_id}",
                        )
                    ],
                    [
                        InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot"),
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
                    [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error initializing bot: {e}", exc_info=True)
        await loading_msg.edit_text(
            "❌ An error occurred while initializing the bot. Please try again later.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")],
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
            await query.message.edit_text(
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
            await query.message.edit_text(
                f"❌ This wallet already has a bot assigned.\n\n"
                f"Each wallet can only have one bot. Please use /bots to manage your existing bot.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🤖 My Bots", callback_data="start_bots")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
            return

        # Store wallet_id for later use
        context.user_data["selected_wallet_id"] = wallet_id
        context.user_data["new_bot_exchange"] = "hyperliquid"
        context.user_data["new_bot_wallet_id"] = wallet_id
        
        # Skip exchange selection - go directly to leverage selection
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
            f"<b>Select Leverage</b>\n\n"
            f"📊 Exchange: <b>Hyperliquid</b>\n\n"
            f"Choose your leverage:\n\n"
            f"💡 <b>4x is recommended</b> for balanced risk/reward\n"
            f"⚠️ Higher leverage = Higher risk & reward",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML",
        )

    except Exception as e:
        logger.error(f"Error creating bot for wallet: {e}", exc_info=True)
        try:
            await query.message.edit_text(
                "❌ An error occurred. Please try again later.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
                ]),
                parse_mode="HTML",
            )
        except:
            pass


async def create_bot_from_callback(query, context):
    """Handle bot creation from callback button - automatically assigns first available wallet"""
    user = query.from_user
    logger.info(f"create_bot_from_callback called for user {user.id}")

    # Get user info
    user_data = api_client.get_user(user.id)
    logger.info(f"User data response: {user_data}")

    if not user_data or user_data.get("error"):
        await query.message.edit_text(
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
        await query.message.edit_text(
            f"❌ {user.first_name}, you don't have any wallets yet.\n\n"
            f"This should not happen. Please contact support.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return

    # Get user's bots to check limit and find available wallets
    bots_response = api_client.get_user_bots(user_uuid)
    assigned_wallet_ids = []
    bot_count = 0
    
    if bots_response and isinstance(bots_response, list):
        bot_count = len(bots_response)
        assigned_wallet_ids = [str(bot.get("wallet_id")) for bot in bots_response]
    
    logger.info(f"User has {bot_count} bots, Assigned wallet IDs: {assigned_wallet_ids}")
    
    # Check if user already has 1 bot (maximum limit)
    if bot_count >= 1:
        logger.info("User already has 1 bot (maximum limit)")
        await query.message.edit_text(
            f"🤖 <b>You're at Your Bot Limit!</b>\n\n"
            f"Hey {user.first_name}, you've reached the maximum of <b>1 active bot</b> per account.\n\n"
            f"<b>💡 Want to create a new bot?</b>\n"
            f"You'll need to delete one of your existing bots first. Don't worry - you can always create a new one!\n\n"
            f"<b>What you can do:</b>\n"
            f"• View and manage your current bots\n"
            f"• Delete an existing bot to make room\n"
            f"• Monitor your bot performance on the dashboard\n\n"
            f"Tap <b>\"Manage Bots\"</b> below to see your active bots.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🤖 Manage My Bots", callback_data="start_bots")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return
    
    # Find first available wallet (one without a bot)
    available_wallet = None
    for wallet in wallets:
        wallet_id = str(wallet.get("wallet_id"))
        if wallet_id not in assigned_wallet_ids:
            available_wallet = wallet
            break
    
    if not available_wallet:
        logger.info("No available wallets (all have bots)")
        await query.message.edit_text(
            f"❌ {user.first_name}, all your wallets already have bots assigned.\n\n"
            f"This should not happen. Please contact support.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🤖 Manage Bots", callback_data="start_bots")],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")]
            ]),
            parse_mode="HTML",
        )
        return
    
    # Automatically use the first available wallet
    wallet_id = available_wallet.get("wallet_id")
    wallet_name = available_wallet.get("name", "Wallet")
    logger.info(f"Using first available wallet: {wallet_id} ({wallet_name})")
    
    # Go directly to exchange selection
    await create_bot_for_specific_wallet(query, context, wallet_id)

