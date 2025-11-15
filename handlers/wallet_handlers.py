"""Wallet-related callback handlers"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.api_client import api_client
from config import DASHBOARD_BASE_URL
import logging

logger = logging.getLogger(__name__)


async def show_wallets_dashboard_impl(user, message, is_from_callback=True):
    """Shared implementation for showing wallets dashboard.
    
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
    
    # Get user data
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await message.edit_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin.",
            parse_mode="HTML",
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    if not user_uuid:
        await message.edit_text(f"❌ {user.first_name}, unable to get your user ID.")
        return

    # Get user's wallets
    wallets_response = api_client.get_user_wallets(user_uuid)

    # Check for actual errors (not empty list)
    if wallets_response is None or (isinstance(wallets_response, dict) and wallets_response.get("error")):
        await message.edit_text(
            f"❌ {user.first_name}, failed to retrieve your wallets.",
            parse_mode="HTML",
        )
        return

    wallets = (
        wallets_response.get("wallets", [])
        if isinstance(wallets_response, dict)
        else wallets_response
    )

    if not wallets or len(wallets) == 0:
        keyboard = [
            [
                InlineKeyboardButton(
                    "🏠 Main Menu", callback_data="start_over"
                ),
                InlineKeyboardButton(
                    "👤 Account Settings", callback_data="start_manage_account"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await message.edit_text(
            f"💼 <b>Your Wallets</b>\n\n"
            f"{user.first_name}, you don't have any wallets yet.\n\n"
            f"<b>Note:</b> Wallets should be automatically created when you signed up. Please contact support if you see this message.",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Display wallets - edit first message, send new ones for additional wallets
    for i, wallet in enumerate(wallets):
        wallet_id = wallet.get("wallet_id", "Unknown")
        wallet_public_key = wallet.get("public_key")
        created_at = wallet.get("created_at", "Unknown")

        # Get wallet name from backend (should be "Wallet 1", "Wallet 2", etc.)
        wallet_name = wallet.get("name", f"Wallet {i + 1}")

        # Check bot assignment status
        user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
        bot_response = api_client.get_user_bots(user_uuid) if user_uuid else None
        assigned_bots = []

        if bot_response and (
            isinstance(bot_response, list)
            or (isinstance(bot_response, dict) and not bot_response.get("error"))
        ):
            for bot in bot_response:
                if bot.get("wallet_id") == wallet_id:
                    assigned_bots.append(bot)

        # Create Arbiscan URL for this specific wallet
        arbiscan_url = f"https://arbiscan.io/address/{wallet_public_key}"

        # Create user-friendly wallet display based on status
        if assigned_bots:
            # Wallet HAS a bot assigned
            bot = assigned_bots[0]
            bot_id = bot.get("bot_id")
            bot_exchange = bot.get("exchange", "Unknown")
            bot_leverage = bot.get("leverage", "N/A")
            bot_initialized = bot.get("is_initialized", False)
            bot_active = bot.get("is_active", False)

            # Determine bot status with clear descriptions
            if not bot_initialized and not bot_active:
                status_emoji = "🔧"
                status_desc = "Setup Required"
                status_help = "⚠️ Bot needs initialization"
            elif bot_initialized and not bot_active:
                status_emoji = "⏸️"
                status_desc = "Ready (Inactive)"
                status_help = "✓ Initialized but not trading"
            elif bot_active and not bot_initialized:
                status_emoji = "🔑"
                status_desc = "Active (Setup Needed)"
                status_help = "⚠️ Needs wallet initialization"
            else:  # initialized and active
                status_emoji = "🚀"
                status_desc = "Active & Trading"
                status_help = "✓ Bot is running"

            wallet_text = f"""💼 <b>{wallet_name}</b> 🤖

<b>Wallet Details:</b>
📍 Address: <code>{wallet_public_key}</code>

<b>Bot Configuration:</b>
{status_emoji} Status: <b>{status_desc}</b>
{status_help}
🏢 Exchange: {bot_exchange.title()}
⚡ Leverage: {bot_leverage}x

💰 <b>Funding:</b>
• Network: <b>Arbitrum</b> (only send on Arbitrum)
• Import wallet to MetaMask using private key

ℹ️ You can have <b>1 wallet and 1 bot</b> per account
"""
                
            keyboard = [
                [InlineKeyboardButton("🔍 View on Arbiscan", url=arbiscan_url)],
                [
                    InlineKeyboardButton("🔑 View Private Key", callback_data=f"view_private_key_{wallet_id}"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            # Edit the first message, send new ones for additional wallets
            if i == 0 and is_from_callback:
                await message.edit_text(wallet_text, reply_markup=reply_markup, parse_mode="HTML")
            else:
                await message.reply_text(wallet_text, reply_markup=reply_markup, parse_mode="HTML")
        
        else:
            # Wallet is AVAILABLE (no bot)
            wallet_text = f"""💼 <b>{wallet_name}</b> ✅

<b>Wallet Details:</b>
📍 Address: <code>{wallet_public_key}</code>

💰 <b>Funding:</b>
• Network: <b>Arbitrum</b> (only send on Arbitrum)
• Required: $100 USDC + ETH for gas
• Import wallet to MetaMask using private key

ℹ️ You can have <b>1 wallet and 1 bot</b> per account
"""

            keyboard = [
                [InlineKeyboardButton("🔍 View on Arbiscan", url=arbiscan_url)],
                [
                    InlineKeyboardButton("🔑 View Private Key", callback_data=f"view_private_key_{wallet_id}"),
                ],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]
        
            reply_markup = InlineKeyboardMarkup(keyboard)
            # Edit the first message, send new ones for additional wallets
            if i == 0 and is_from_callback:
                await message.edit_text(wallet_text, reply_markup=reply_markup, parse_mode="HTML")
            else:
                await message.reply_text(wallet_text, reply_markup=reply_markup, parse_mode="HTML")


async def show_wallets_dashboard(query, context):
    """Show wallets dashboard - callback wrapper"""
    user = query.from_user
    await show_wallets_dashboard_impl(user, query.message, is_from_callback=True)


async def show_private_key(query, context, wallet_id):
    """Show wallet private key to user with security warning"""
    user = query.from_user
    
    try:
        # Get user info first
        user_data = api_client.get_user(user.id)
        if not user_data or user_data.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve user information. Please try again later.",
                parse_mode="HTML",
            )
            return
        
        user_uuid = str(user_data.get("user_id"))
        
        # Fetch all wallet keys for the user (includes private keys)
        keys_response = api_client.get_user_keys(user_uuid)
        
        if not keys_response or keys_response.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve wallet keys. Please try again later.",
                parse_mode="HTML",
            )
            return
        
        # Find the specific wallet by ID
        wallets = keys_response.get("wallets", [])
        wallet = None
        for w in wallets:
            if str(w.get("wallet_id")) == str(wallet_id):
                wallet = w
                break
        
        if not wallet:
            await query.message.edit_text(
                "❌ Wallet not found.",
                parse_mode="HTML",
            )
            return
        
        wallet_name = wallet.get("name", "Wallet")
        public_key = wallet.get("public_key", "N/A")
        private_key = wallet.get("private_key")
        
        if not private_key:
            await query.message.edit_text(
                "❌ Private key not available for this wallet.",
                parse_mode="HTML",
            )
            return
        
        # Check if this wallet has a bot assigned
        bots_response = api_client.get_user_bots(user_uuid)
        bot_id = None
        if bots_response and isinstance(bots_response, list):
            for bot in bots_response:
                if str(bot.get("wallet_id")) == str(wallet_id):
                    bot_id = bot.get("bot_id")
                    break
        
        # Store bot_id in context and create appropriate back button
        if bot_id:
            # Store bot_id in context for back navigation (avoiding UUID in callback_data)
            context.user_data["current_bot_id"] = str(bot_id)
            back_button = InlineKeyboardButton("◀️ Back to Bot", callback_data="back_to_current_bot")
        else:
            back_button = InlineKeyboardButton("🤖 Back to Bots", callback_data="start_bots")
        
        # Send private key with security warning
        await query.message.edit_text(
            f"🔑 <b>Private Key for {wallet_name}</b>\n\n"
            f"📍 <b>Wallet Address:</b>\n<code>{public_key}</code>\n\n"
            f"🔐 <b>Private Key:</b>\n<code>{private_key}</code>\n\n"
            f"⚠️ <b>SECURITY WARNING:</b>\n"
            f"• NEVER share your private key with anyone!\n"
            f"• Anyone with this key has FULL access to your funds\n\n"
            f"📱 <b>Import to MetaMask:</b>\n"
            f"• Use this private key to import account\n"
            f"• Add Arbitrum network (Chain ID: 42161)\n\n"
            f"💰 Only send funds on <b>Arbitrum</b>\n\n"
            f"ℹ️ You can have <b>1 wallet and 1 bot</b> per account.",
            reply_markup=InlineKeyboardMarkup([
                [back_button],
                [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
            ]),
            parse_mode="HTML",
        )
        
    except Exception as e:
        logger.error(f"Error showing private key: {e}", exc_info=True)
        await query.message.edit_text(
            "❌ An error occurred while retrieving the private key. Please try again later.",
            parse_mode="HTML",
        )


async def show_single_wallet_info(query, context, wallet_id):
    """Show specific wallet information (for bot creation success screen)"""
    user = query.from_user
    
    try:
        # Get user info first
        user_data = api_client.get_user(user.id)
        if not user_data or user_data.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve user information. Please try again later.",
                parse_mode="HTML",
            )
            return
        
        user_uuid = str(user_data.get("user_id"))
        
        # Get wallet info
        wallet_response = api_client.get_wallet_by_id(wallet_id)
        
        if not wallet_response or wallet_response.get("error"):
            await query.message.edit_text(
                "❌ Unable to retrieve wallet information.",
                parse_mode="HTML",
            )
            return
        
        wallet_name = wallet_response.get("name", "Wallet")
        wallet_address = wallet_response.get("public_key", "N/A")
        
        # Check if this wallet has a bot
        bot_response = api_client.get_user_bots(user_uuid)
        bot = None
        if bot_response and isinstance(bot_response, list):
            for b in bot_response:
                if str(b.get("wallet_id")) == str(wallet_id):
                    bot = b
                    break
        
        # Create Arbiscan URL
        arbiscan_url = f"https://arbiscan.io/address/{wallet_address}"
        
        if bot:
            # Wallet has a bot assigned
            bot_exchange = bot.get("exchange", "Unknown")
            bot_leverage = bot.get("leverage", "N/A")
            bot_initialized = bot.get("is_initialized", False)
            bot_active = bot.get("is_active", False)
            
            # Determine bot status
            if not bot_initialized and not bot_active:
                status_emoji = "🔧"
                status_desc = "Setup Required"
            elif bot_initialized and not bot_active:
                status_emoji = "⏸️"
                status_desc = "Ready (Inactive)"
            elif bot_active:
                status_emoji = "🚀"
                status_desc = "Active & Trading"
            else:
                status_emoji = "🔑"
                status_desc = "Setup Needed"
            
            wallet_text = f"""💼 <b>{wallet_name}</b> 🤖

<b>Wallet Details:</b>
📍 Address: <code>{wallet_address}</code>

<b>Bot Configuration:</b>
{status_emoji} Status: <b>{status_desc}</b>
🏢 Exchange: {bot_exchange.title()}
⚡ Leverage: {bot_leverage}x

💰 <b>Funding:</b>
• Network: <b>Arbitrum</b> (only send on Arbitrum)
• Required: $100 USDC + ETH for gas
• Import wallet to MetaMask using private key

ℹ️ You can have <b>1 wallet and 1 bot</b> per account"""
        else:
            # Wallet is available (no bot)
            wallet_text = f"""💼 <b>{wallet_name}</b> ✅

<b>Wallet Details:</b>
📍 Address: <code>{wallet_address}</code>

💰 <b>Funding:</b>
• Network: <b>Arbitrum</b> (only send on Arbitrum)
• Required: $100 USDC + ETH for gas
• Import wallet to MetaMask using private key

ℹ️ You can have <b>1 wallet and 1 bot</b> per account"""
        
        keyboard = [
            [InlineKeyboardButton("🔍 View on Arbiscan", url=arbiscan_url)],
            [
                InlineKeyboardButton("🔑 View Private Key", callback_data=f"view_private_key_{wallet_id}"),
            ],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="start_over")],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(wallet_text, reply_markup=reply_markup, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error showing wallet info: {e}", exc_info=True)
        await query.message.edit_text(
            "❌ An error occurred while retrieving wallet information. Please try again later.",
            parse_mode="HTML",
        )

