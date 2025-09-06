import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from api_client import api_client

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Get logger
logger = logging.getLogger(__name__)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    
    # Create inline keyboard for consent
    keyboard = [
        [
            InlineKeyboardButton("✅ I Accept", callback_data="consent_accept"),
            InlineKeyboardButton("❌ Decline", callback_data="consent_decline")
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
    
    await update.message.reply_text(welcome_message, reply_markup=reply_markup, parse_mode='HTML')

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
            "is_bot": user.is_bot
        }
        
        # Try to register user with API
        api_response = api_client.register_user(user_data)
        
        if api_response and not api_response.get("error"):
            # User successfully registered
            await query.edit_message_text(
                f"🎉 Great! {user.first_name}, you've successfully signed up for Xtreamly!\n\n"
                "You can now use all the bot features. Type /help to see available commands.",
                parse_mode='HTML'
            )
            logger.info(f"User {user.id} ({user.username}) accepted consent and registered with API")
        elif api_response and api_response.get("error") and api_response.get("status_code") == 400:
            # User already exists
            await query.edit_message_text(
                f"👋 Welcome back, {user.first_name}!\n\n"
                "You're already signed up for Xtreamly! 🎉\n\n"
                "You can use all the bot features. Type /help to see available commands.",
                parse_mode='HTML'
            )
            logger.info(f"User {user.id} ({user.username}) already exists, showing welcome back message")
        else:
            # API error or connection issue - offer to delete if user was created
            await query.edit_message_text(
                f"⚠️ Sorry, {user.first_name}!\n\n"
                "There was an issue connecting to our servers during registration.\n\n"
                "If you were partially registered, you can use /delete to remove your account and try again.\n\n"
                "Otherwise, please try again later or contact support.",
                parse_mode='HTML'
            )
            logger.warning(f"User {user.id} ({user.username}) accepted consent but API registration failed")
        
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
                    parse_mode='HTML'
                )
                logger.info(f"User {user.id} ({user.username}) declined consent and was removed from database")
            else:
                await query.edit_message_text(
                    f"😔 No problem, {user.first_name}!\n\n"
                    "If you change your mind, just type /start again to review our terms and sign up.\n\n"
                    "Thank you for your interest in Xtreamly!",
                    parse_mode='HTML'
                )
                logger.warning(f"User {user.id} ({user.username}) declined consent but couldn't be removed from database")
        else:
            # User doesn't exist, just show decline message
            await query.edit_message_text(
                f"😔 No problem, {user.first_name}!\n\n"
                "If you change your mind, just type /start again to review our terms and sign up.\n\n"
                "Thank you for your interest in Xtreamly!",
                parse_mode='HTML'
            )
            logger.info(f"User {user.id} ({user.username}) declined consent")

async def delete_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle delete confirmation callback."""
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    
    if query.data == "delete_confirm":
        # User confirmed deletion
        delete_response = api_client.delete_user_by_telegram_id(user.id)
        
        if delete_response and not delete_response.get("error"):
            await query.edit_message_text(
                f"🗑️ {user.first_name}, your account has been successfully deleted.\n\n"
                "All your data has been removed from our systems.\n\n"
                "If you change your mind, you can always use /start to create a new account.\n\n"
                "Thank you for using Xtreamly!",
                parse_mode='HTML'
            )
            logger.info(f"User {user.id} ({user.username}) confirmed account deletion")
        else:
            await query.edit_message_text(
                f"❌ Sorry, {user.first_name}!\n\n"
                "There was an error deleting your account. Please try again later or contact support.\n\n"
                "Your account is still active.",
                parse_mode='HTML'
            )
            logger.error(f"Failed to delete user {user.id} ({user.username}) account")
    
    elif query.data == "delete_cancel":
        # User cancelled deletion
        await query.edit_message_text(
            f"✅ {user.first_name}, account deletion cancelled.\n\n"
            "Your account remains active. Use /help to see available commands.",
            parse_mode='HTML'
        )
        logger.info(f"User {user.id} ({user.username}) cancelled account deletion")

async def delete_wallet_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle wallet deletion callback."""
    try:
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        logger.info(f"Delete wallet callback received: {query.data} from user {user.id} ({user.username})")
        
        if query.data == "delete_wallet_cancel":
            # User cancelled wallet deletion
            await query.edit_message_text(
                f"✅ {user.first_name}, wallet deletion cancelled.\n\n"
                "Your wallets remain safe. Use /wallets to view them.",
                parse_mode='HTML'
            )
            logger.info(f"User {user.id} ({user.username}) cancelled wallet deletion")
            return
    
        # Extract wallet_id from callback data using mapping
        if query.data.startswith("del_w_"):
            wallet_mapping = context.user_data.get('wallet_mapping', {})
            wallet_id = wallet_mapping.get(query.data)
            
            if not wallet_id:
                await query.edit_message_text(
                    f"❌ {user.first_name}, wallet selection expired. Please use /delete_wallet again.",
                    parse_mode='HTML'
                )
                logger.error(f"Wallet mapping not found for callback data: {query.data}")
                return
            
            # Show confirmation dialog
            keyboard = [
                [
                    InlineKeyboardButton("🗑️ Yes, Delete Wallet", callback_data=f"confirm_del_{query.data}"),
                    InlineKeyboardButton("❌ Cancel", callback_data="delete_wallet_cancel")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            # Show only first 8 chars of wallet_id for display
            display_id = f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
            
            await query.edit_message_text(
                f"⚠️ <b>Confirm Wallet Deletion</b>\n\n"
                f"{user.first_name}, are you absolutely sure you want to delete this wallet?\n\n"
                f"🔑 <b>Wallet ID:</b> <code>{display_id}</code>\n\n"
                f"⚠️ <b>This action cannot be undone!</b>\n"
                f"All data associated with this wallet will be permanently removed.",
                reply_markup=reply_markup,
                parse_mode='HTML'
            )
            logger.info(f"User {user.id} ({user.username}) requested deletion confirmation for wallet {display_id}")
            return
    
        # Handle confirmed deletion
        if query.data.startswith("confirm_del_"):
            wallet_mapping = context.user_data.get('wallet_mapping', {})
            original_callback = query.data.replace("confirm_del_", "")
            wallet_id = wallet_mapping.get(original_callback)
            
            if not wallet_id:
                await query.edit_message_text(
                    f"❌ {user.first_name}, wallet selection expired. Please use /delete_wallet again.",
                    parse_mode='HTML'
                )
                logger.error(f"Wallet mapping not found for confirmation callback: {query.data}")
                return
            
            # Get wallet info for display
            display_id = f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
            
            # Delete wallet via API
            logger.info(f"Attempting to delete wallet with wallet_id: {wallet_id} (type: {type(wallet_id)}, length: {len(str(wallet_id))})")
            delete_response = api_client.delete_wallet(str(wallet_id))
            
            if delete_response and not delete_response.get("error"):
                await query.edit_message_text(
                    f"✅ <b>Wallet Deleted Successfully!</b>\n\n"
                    f"{user.first_name}, your wallet has been permanently deleted:\n\n"
                    f"🔑 <b>Wallet ID:</b> <code>{display_id}</code>\n\n"
                    f"All associated data has been removed from our systems.\n\n"
                    f"Use /wallets to view your remaining wallets or /create_wallet to create a new one.",
                    parse_mode='HTML'
                )
                logger.info(f"User {user.id} ({user.username}) successfully deleted wallet {display_id}")
            else:
                error_detail = delete_response.get("detail", "Unknown error") if delete_response else "No response from server"
                await query.edit_message_text(
                    f"❌ <b>Wallet Deletion Failed</b>\n\n"
                    f"{user.first_name}, there was an error deleting your wallet:\n\n"
                    f"🔑 <b>Wallet ID:</b> <code>{display_id}</code>\n"
                    f"❌ <b>Error:</b> {error_detail}\n\n"
                    f"Please try again later or contact support if the problem persists.",
                    parse_mode='HTML'
                )
                logger.error(f"Failed to delete wallet {display_id} for user {user.id} ({user.username}): {error_detail}")
    
    except Exception as e:
        logger.error(f"Error in delete_wallet_callback: {e}")
        try:
            await query.edit_message_text(
                f"❌ {user.first_name}, there was an unexpected error processing your request.\n\n"
                "Please try again later or contact support.",
                parse_mode='HTML'
            )
        except Exception:
            pass  # If we can't even send an error message, just log it

async def wallets_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View all user wallets."""
    user = update.effective_user
    
    # Get user data first
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to be registered first.\n\n"
            "Use /start to create an account.",
            parse_mode='HTML'
        )
        return
    
    user_id = user_data.get("user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID.\n\n"
            "Please try again later or contact support.",
            parse_mode='HTML'
        )
        return
    
    # Get user wallets
    wallets_response = api_client.get_user_wallets(str(user_id))
    logger.info(f"Get user wallets API response: {wallets_response}")
    if not wallets_response or wallets_response.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to fetch your wallets.\n\n"
            "Please try again later or contact support.",
            parse_mode='HTML'
        )
        return
    
    wallets = wallets_response.get("wallets", [])
    total = wallets_response.get("total", 0)
    
    if total == 0:
        wallets_text = f"""💼 <b>Your Wallets</b>

{user.first_name}, you don't have any wallets yet.

Use /create_wallet to create your first wallet!"""
    else:
        wallets_text = f"""💼 <b>Your Wallets</b> ({total} total)

"""
        for i, wallet in enumerate(wallets, 1):
            created_at = wallet.get("created_at", "Unknown")
            # Ensure created_at doesn't contain HTML or special characters
            if isinstance(created_at, str):
                created_at = created_at.replace('<', '&lt;').replace('>', '&gt;')
            
            wallet_id = wallet.get("wallet_id", "Unknown")
            # Show only first 8 chars of wallet_id for display
            display_id = f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
            
            wallets_text += f"""<b>{i}.</b> Wallet ID: <code>{display_id}</code>
   📅 Created: {created_at}

"""
        
        wallets_text += "Use /delete_wallet to remove a wallet."
    
    await update.message.reply_text(wallets_text, parse_mode='HTML')

async def create_wallet_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Create a new wallet for the user."""
    user = update.effective_user
    
    # Get user data first
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to be registered first.\n\n"
            "Use /start to create an account.",
            parse_mode='HTML'
        )
        return
    
    user_id = user_data.get("user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID.\n\n"
            "Please try again later or contact support.",
            parse_mode='HTML'
        )
        return
    
    # Create wallet data - API will handle key generation
    wallet_data = {
        "user_id": user_id,
        "meta_data": {
            "created_via": "telegram_bot",
            "telegram_user_id": user.id
        }
    }
    
    # Create wallet via API
    wallet_response = api_client.create_wallet(wallet_data)
    logger.info(f"Create wallet API response: {wallet_response}")
    if not wallet_response or wallet_response.get("error"):
        error_detail = wallet_response.get("detail", "Unknown error") if wallet_response else "No response"
        
        # Handle specific error cases
        if "Wallet limit exceeded" in error_detail:
            await update.message.reply_text(
                f"❌ {user.first_name}, you've reached the maximum number of wallets!\n\n"
                f"Error: {error_detail}\n\n"
                "Use /wallets to view your existing wallets or /delete_wallet to remove one before creating a new one.",
                parse_mode='HTML'
            )
        else:
            await update.message.reply_text(
                f"❌ {user.first_name}, failed to create wallet.\n\n"
                f"Error: {error_detail}\n\n"
                "Please try again later or contact support.",
                parse_mode='HTML'
            )
        return
    
    # Success message
    created_wallet = wallet_response
    wallet_id = created_wallet.get('wallet_id', 'Unknown')
    
    success_text = f"""✅ Wallet Created Successfully!

{user.first_name}, your new wallet has been created!

🔑 Wallet ID: {str(wallet_id)[:8]}...

⚠️ Important: Your wallet is securely stored. Never share your private keys with anyone!

Use /wallets to view all your wallets."""
    
    await update.message.reply_text(success_text)
    logger.info(f"User {user.id} ({user.username}) created wallet {wallet_id}")

async def delete_wallet_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Delete a wallet."""
    user = update.effective_user
    
    # Get user data first
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you need to be registered first.\n\n"
            "Use /start to create an account.",
            parse_mode='HTML'
        )
        return
    
    user_id = user_data.get("user_id")
    if not user_id:
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID.\n\n"
            "Please try again later or contact support.",
            parse_mode='HTML'
        )
        return
    
    # Get user wallets to show options
    wallets_response = api_client.get_user_wallets(str(user_id))
    if not wallets_response or wallets_response.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, unable to fetch your wallets.\n\n"
            "Please try again later or contact support.",
            parse_mode='HTML'
        )
        return
    
    wallets = wallets_response.get("wallets", [])
    if not wallets:
        await update.message.reply_text(
            f"💼 {user.first_name}, you don't have any wallets to delete.\n\n"
            "Use /create_wallet to create a wallet first.",
            parse_mode='HTML'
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
        if not wallet_id:
            logger.error(f"Wallet {i} missing wallet_id: {wallet}")
            continue
        
        # Show only first 8 chars of wallet_id for display
        display_id = f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
        
        wallets_text += f"<b>{i}.</b> Wallet ID: <code>{display_id}</code>\n   📅 Created: {created_at}\n\n"
        
        # Use short callback data with index (max 64 chars: "del_w_123" = 9 chars)
        callback_data = f"del_w_{i}"
        logger.info(f"Wallet {i} - wallet_id: {wallet_id} (type: {type(wallet_id)}, length: {len(str(wallet_id))})")
        wallet_mapping[callback_data] = wallet_id
        keyboard.append([InlineKeyboardButton(
            f"🗑️ Delete Wallet {i}",
            callback_data=callback_data
        )])
        logger.info(f"Created delete button for wallet {i} with callback_data: {callback_data} (length: {len(callback_data)})")
    
    # Store mapping and wallets in context for later use
    context.user_data['wallet_mapping'] = wallet_mapping
    context.user_data['current_wallets'] = wallets
    
    # Add cancel button
    keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="delete_wallet_cancel")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    wallets_text += "⚠️ <b>Warning:</b> Wallet deletion cannot be undone!"
    
    logger.info(f"Created keyboard with {len(keyboard)} buttons for user {user.id}")
    await update.message.reply_text(wallets_text, parse_mode='HTML', reply_markup=reply_markup)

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

<b>Getting Started:</b>
1. Use /start to begin the signup process
2. Review our Terms and Conditions
3. Accept to continue or decline to exit

<b>Account Management:</b>
- Use /profile to view your account details
- Use /delete to remove your account if needed
- If you get errors during signup, use /delete to clean up and try again

This is the Xtreamly Telegram Bot created with python-telegram-bot."""
    await update.message.reply_text(help_text, parse_mode='HTML')

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Check API connectivity and bot status."""
    # Check API health
    api_healthy = api_client.health_check()
    
    if api_healthy:
        status_text = f"""🟢 <b>Bot Status: Online</b>

✅ API Connection: Connected
🌐 Environment: {api_client.session.headers.get('User-Agent', 'Unknown')}
🔗 API URL: {api_client.base_url}

Everything is working perfectly! 🎉"""
    else:
        status_text = f"""🟡 <b>Bot Status: Limited</b>

❌ API Connection: Disconnected
🌐 Environment: {api_client.session.headers.get('User-Agent', 'Unknown')}
🔗 API URL: {api_client.base_url}

The bot is running but cannot connect to the API server. Some features may be limited."""
    
    await update.message.reply_text(status_text, parse_mode='HTML')

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View user profile from API."""
    user = update.effective_user
    
    # Try to get user data from API
    user_data = api_client.get_user(user.id)
    
    if user_data and not user_data.get("error"):
        profile_text = f"""👤 <b>Your Profile</b>

🆔 User ID: <code>{user_data.get('user_id', 'N/A')}</code>
📱 Telegram ID: <code>{user.id}</code>
👤 Username: @{user.username or 'Not set'}
📛 Name: {user.first_name} {user.last_name or ''}
🌐 Language: {user.language_code or 'Not set'}
🤖 Bot: {'Yes' if user.is_bot else 'No'}
✅ Status: {'Enabled' if user_data.get('enabled') else 'Disabled'}
📅 Created: {user_data.get('created_at', 'Unknown')}"""
    else:
        profile_text = f"""👤 <b>Your Profile (Local)</b>

🆔 Telegram ID: <code>{user.id}</code>
👤 Username: @{user.username or 'Not set'}
📛 Name: {user.first_name} {user.last_name or ''}
🌐 Language: {user.language_code or 'Not set'}
🤖 Bot: {'Yes' if user.is_bot else 'No'}

⚠️ <b>Note:</b> Cannot fetch data from API server"""
    
    await update.message.reply_text(profile_text, parse_mode='HTML')

async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Delete user account."""
    user = update.effective_user
    
    # Check if user exists
    user_data = api_client.get_user(user.id)
    
    if not user_data or user_data.get("error"):
        await update.message.reply_text(
            f"❌ {user.first_name}, you don't have an account to delete.\n\n"
            "Use /start to create an account first.",
            parse_mode='HTML'
        )
        return
    
    # Create confirmation keyboard
    keyboard = [
        [
            InlineKeyboardButton("🗑️ Yes, Delete My Account", callback_data="delete_confirm"),
            InlineKeyboardButton("❌ Cancel", callback_data="delete_cancel")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"⚠️ **Account Deletion Confirmation**\n\n"
        f"{user.first_name}, are you sure you want to delete your account?\n\n"
        "This action cannot be undone and will remove all your data.\n\n"
        "Click 'Yes, Delete My Account' to confirm or 'Cancel' to keep your account.",
        reply_markup=reply_markup,
        parse_mode='HTML'
    )

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log Errors caused by Updates."""
    logger.warning('Update "%s" caused error "%s"', update, context.error)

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
    
    # Add callback query handlers
    application.add_handler(CallbackQueryHandler(consent_callback, pattern="^consent_"))
    application.add_handler(CallbackQueryHandler(delete_wallet_callback, pattern="^(del_w_|confirm_del_|delete_wallet_cancel)"))
    application.add_handler(CallbackQueryHandler(delete_callback, pattern="^delete_(confirm|cancel)$"))
    
    # Add error handler
    application.add_error_handler(error_handler)

    # Start the bot
    logger.info("Starting bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
