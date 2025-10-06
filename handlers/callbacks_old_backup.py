"""
Callback query handlers for the Telegram bot.
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from config import DASHBOARD_BASE_URL

# from decorators import SentryUserContext
from services.api_client import api_client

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


async def profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle profile-related callbacks."""
    query = update.callback_query
    await query.answer()

    # Handle profile-specific callbacks here if needed
    pass


async def consent_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle consent/terms callbacks."""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "consent_terms":
        # Show comprehensive terms and conditions
        terms_text = """⚠️ <b>Xtreamly AI Bot – Risk Disclaimer</b>

<b>AUM TIER STRUCTURE:</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>≤$2,000 AUM:</b>
• $45 Upfront Subscription (every 3 months)
• 5% High-Water-Mark Fee
• 5 bps management fee per position
❌ No Idle Yield participation
✅ Gas & Position Fees Sponsored

<b>>$2,000 AUM:</b>
• 30% Idle Yield Cut
• 15% High-Water-Mark Fee
• 15 bps management fee per position
✅ Gas & Position Fees Sponsored
✅ 70% Idle Yield addition to PNL

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>⚠️ KEY RISKS & TERMS:</b>

<b>🤖 AI RISKS:</b>
• AI can make mistakes or mispredict
• May result in significant losses
• No guarantees of accuracy

<b>💰 NO GUARANTEES:</b>
• Profits, yields, rewards never guaranteed
• Can lose all invested capital
• Past performance ≠ future results

<b>🔐 YOUR RESPONSIBILITY:</b>
• Secure your private keys
• Ensure sufficient funds/gas
• Monitor dashboard regularly

<b>⚖️ LIABILITY LIMITATION:</b>
• Xtreamly not responsible for losses
• Trade at your own risk
• No liability for errors or missed rewards

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>By using Xtreamly AI Trading Bot:</b>

<b>🤖 AI-Driven Trading:</b>
• Fully automated AI-powered trading
• AI decisions may result in losses

<b>📊 Incentives & Cashback:</b>
• Only paid if AUM meets tier minimums
• Only if trades generate revenue
• No guaranteed incentives

<b>⚠️ ASSUMPTION OF RISK:</b>
• You trade at your own risk
• Full responsibility for all outcomes
• Xtreamly provides tools, not advice"""

        keyboard = [
            [
                InlineKeyboardButton("⬅️ Back", callback_data="consent_back"),
                InlineKeyboardButton("✅ I Accept", callback_data="consent_agree"),
            ],
            [
                InlineKeyboardButton("❌ I Decline", callback_data="consent_disagree"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text(terms_text, parse_mode="HTML")

    elif query.data == "consent_agree":
        # User agreed to terms - register them
        await register_user_and_show_main_menu(query, context)
    elif query.data == "consent_disagree":
        # User disagreed
        await query.message.reply_text(
            f"❌ {user.first_name}, you must agree to the Terms and Conditions to use this bot.\n\n"
            "Please contact support if you have concerns about our terms.",
            parse_mode="HTML",
        )
    elif query.data == "consent_back":
        # Go back to initial consent screen
        keyboard = [
            [
                InlineKeyboardButton(
                    "📋 Terms & Conditions", callback_data="consent_terms"
                ),
                InlineKeyboardButton("✅ I Agree", callback_data="consent_agree"),
            ],
            [
                InlineKeyboardButton("❌ I Disagree", callback_data="consent_disagree"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text(
            f"👋 <b>Welcome to Xtreamly!</b>\n\n"
            f"Hello {user.first_name}! I'm your trading bot assistant.\n\n"
            f"<b>Before we begin, please review and accept our Terms and Conditions.</b>",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )


async def delete_wallet_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Handle wallet deletion callback."""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "delete_wallet_cancel":
        # User cancelled wallet deletion
        await query.message.reply_text(
            f"✅ {user.first_name}, wallet deletion cancelled.\n\n"
            "Use /wallets to view your wallets.",
            parse_mode="HTML",
        )
        return

    # Extract wallet_id from callback data using mapping
    if query.data.startswith("del_w_"):
        wallet_mapping = context.user_data.get("wallet_mapping", {})
        logger.info(f"Wallet mapping {wallet_mapping}")
        wallet_id = wallet_mapping.get(query.data)

        wallet_to_be_deleted = api_client.get_wallet_by_id(wallet_id)
        logger.info(f"Wallet to be deleted (if confirmed) {wallet_to_be_deleted}")

        if (not wallet_id) or (not wallet_to_be_deleted):
            await query.message.reply_text(
                f"❌ {user.first_name}, wallet selection expired. Please use /delete_wallet again.",
                parse_mode="HTML",
            )
            return

        wallet_public_key = wallet_to_be_deleted["public_key"]
        user_id = wallet_to_be_deleted["user_id"]
        user_wallet_keys = api_client.get_user_keys(str(user_id))
        logger.info(f"Wallet Keys: {user_wallet_keys}")
        wallet_private_key = ""

        for wallet in user_wallet_keys.get("wallets", []):
            if wallet.get("wallet_id") == wallet_id:
                wallet_private_key = wallet.get("private_key")

        if not wallet_private_key:
            await query.message.reply_text(
                f"❌ Error in getting private key",
                parse_mode="HTML",
            )
            return

        # Show confirmation
        keyboard = [
            [
                InlineKeyboardButton(
                    "✅ Yes, Delete", callback_data=f"confirm_del_{query.data}"
                ),
                InlineKeyboardButton("❌ Cancel", callback_data="delete_wallet_cancel"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        # Show only first 8 chars of wallet_id for display
        display_id = (
            f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
        )

        await query.message.reply_text(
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

    # Handle confirmed deletion
    if query.data.startswith("confirm_del_"):
        wallet_mapping = context.user_data.get("wallet_mapping", {})
        original_callback = query.data.replace("confirm_del_", "")
        wallet_id = wallet_mapping.get(original_callback)

        if not wallet_id:
            await query.message.reply_text(
                f"❌ {user.first_name}, wallet selection expired. Please use /delete_wallet again.",
                parse_mode="HTML",
            )
            return

        # Get wallet info for display
        display_id = (
            f"{str(wallet_id)[:8]}..." if len(str(wallet_id)) > 8 else str(wallet_id)
        )

        # Delete wallet via API
        logger.info(
            f"Attempting to delete wallet with wallet_id: {wallet_id} (type: {type(wallet_id)}, length: {len(str(wallet_id))})"
        )
        delete_response = api_client.delete_wallet(str(wallet_id))

        if delete_response and not delete_response.get("error"):
            await query.message.reply_text(
                f"✅ <b>Wallet Deleted Successfully!</b>\n\n"
                f"{user.first_name}, wallet <code>{display_id}</code> has been permanently deleted.\n\n"
                f"<b>Important:</b> Make sure you have backed up your private key!\n\n"
                f"Create a new wallet with /create_wallet.",
                parse_mode="HTML",
            )
            logger.info(f"Deleted wallet {wallet_id} for user {user.id}")
        else:
            error_detail = (
                delete_response.get("detail", "Unknown error")
                if delete_response
                else "No response"
            )
            keyboard = [
                [
                    InlineKeyboardButton(
                        "Main Menu",
                        callback_data="start_over",
                    ),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(
                f"❌ <b>Failed to Delete Wallet</b>\n\n"
                f"{user.first_name}, unable to delete the wallet.\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again later.",
                parse_mode="HTML",
                reply_markup=reply_markup,
            )


async def bot_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle bot management callback queries"""
    query = update.callback_query
    await query.answer()
    try:
        logger.info(
            f"[bot_callback] data={getattr(update.callback_query, 'data', None)}"
        )
    except Exception:
        pass

    if query.data == "bot_exchange_gmx":
        logger.info("Handling bot_exchange_gmx callback")
        await select_bot_exchange(query, context, "GMX")
    elif query.data == "bot_exchange_hyperliquid":
        logger.info("Handling bot_exchange_hyperliquid callback")
        await select_bot_exchange(query, context, "HyperLiquid")
    elif query.data.startswith("bot_leverage_"):
        leverage = query.data.replace("bot_leverage_", "")
        logger.info(f"Handling bot_leverage_{leverage} callback")
        await select_bot_leverage(query, context, int(leverage))

    elif query.data.startswith("select_wallet_"):
        try:
            # User selected a wallet, now show bot name selection
            logger.info(f"Processing wallet selection: {query.data}")
            wallet_index = int(query.data.split("_")[2])
            available_wallets = context.user_data.get("available_wallets", [])
            logger.info(
                f"Available wallets count: {len(available_wallets)}, selected index: {wallet_index}"
            )

            if wallet_index < len(available_wallets):
                selected_wallet = available_wallets[wallet_index]
                logger.info(f"Selected wallet: {selected_wallet}")

                context.user_data["selected_wallet"] = selected_wallet
                context.user_data["selected_wallet_id"] = selected_wallet["wallet_id"]

                # Initialize bot_config here
                context.user_data["bot_config"] = {}
                logger.info("Initialized bot_config, calling show_bot_name_selection")

                await show_bot_name_selection(query, context)
                logger.info("show_bot_name_selection completed successfully")
            else:
                logger.error(
                    f"Wallet index {wallet_index} out of range for {len(available_wallets)} wallets"
                )
                await query.message.reply_text(
                    "❌ Wallet selection error. Please try again with /create_bot."
                )
        except Exception as e:
            logger.error(f"Error in select_wallet_ callback: {e}", exc_info=True)
            await query.message.reply_text(
                "❌ An error occurred during wallet selection. Please try again with /create_bot."
            )

    elif query.data.startswith("bot_name_"):
        # Handle predefined bot names
        if query.data == "bot_name_custom":
            # Set conversation state to wait for custom name input
            context.user_data["bot_config_step"] = "name_custom"
            await query.message.reply_text(
                "✏️ <b>Custom Bot Name</b>\n\n"
                "Please enter a custom name for your bot:\n\n"
                "<i>Or send /cancel to go back.</i>",
                parse_mode="HTML",
            )
        else:
            # Get the index and use predefined names
            bot_name_index = int(query.data.split("_")[2])
            bot_names = [
                "My Trading Bot",
                "ETH Trader",
                "BTC Bot",
                "Crypto Trader",
                "DeFi Bot",
            ]

            if bot_name_index < len(bot_names):
                bot_name = bot_names[bot_name_index]
                # Initialize bot_config if it doesn't exist
                if "bot_config" not in context.user_data:
                    context.user_data["bot_config"] = {}
                context.user_data["bot_config"]["name"] = bot_name
                await show_exchange_selection(query, context)

    elif query.data.startswith("exchange_"):
        exchange_raw = query.data.split("_")[1]
        # Convert to proper exchange names for API
        exchange_mapping = {"hyperliquid": "HyperLiquid", "gmx": "GMX"}
        exchange = exchange_mapping.get(exchange_raw, exchange_raw.title())

        # Initialize bot_config if it doesn't exist
        if "bot_config" not in context.user_data:
            context.user_data["bot_config"] = {}
        context.user_data["bot_config"]["exchange"] = exchange
        await show_token_selection(query, context)

    elif query.data.startswith("token_"):
        if query.data == "token_custom":
            # Set conversation state to wait for custom token input
            context.user_data["bot_config_step"] = "token_custom"
            await query.message.reply_text(
                "✏️ <b>Custom Token</b>\n\n"
                "Please enter a custom token symbol (e.g., ETH, BTC, SOL):\n\n"
                "<i>Or send /cancel to go back.</i>",
                parse_mode="HTML",
            )
        else:
            token_index = int(query.data.split("_")[1])
            tokens = ["ETH", "BTC", "SOL"]

            if token_index < len(tokens):
                token = tokens[token_index]
                # Initialize bot_config if it doesn't exist
                if "bot_config" not in context.user_data:
                    context.user_data["bot_config"] = {}
                context.user_data["bot_config"]["token"] = token
                await show_size_selection(query, context)

    elif query.data.startswith("size_"):
        if query.data == "size_custom":
            # Set conversation state to wait for custom size input
            context.user_data["bot_config_step"] = "size_custom"
            await query.message.reply_text(
                "✏️ <b>Custom Position Size</b>\n\n"
                "Please enter a custom position size in USD:\n\n"
                "<i>Or send /cancel to go back.</i>",
                parse_mode="HTML",
            )
        else:
            # Get the percentage and calculate size
            size_percent = query.data.split("_")[1]
            # Initialize bot_config if it doesn't exist
            if "bot_config" not in context.user_data:
                context.user_data["bot_config"] = {}
            context.user_data["bot_config"]["size"] = size_percent
            await show_leverage_selection(query, context)

    elif query.data.startswith("leverage_"):
        if query.data == "leverage_custom":
            # Set conversation state to wait for custom leverage input
            context.user_data["bot_config_step"] = "leverage_custom"
            await query.message.reply_text(
                "✏️ <b>Custom Leverage</b>\n\n"
                "Please enter a custom leverage (1-100):\n\n"
                "<i>Or send /cancel to go back.</i>",
                parse_mode="HTML",
            )
        else:
            # Get the leverage value
            leverage = query.data.split("_")[1]
            # Initialize bot_config if it doesn't exist
            if "bot_config" not in context.user_data:
                context.user_data["bot_config"] = {}
            context.user_data["bot_config"]["leverage"] = leverage
            await show_configuration_summary(query, context)

    elif query.data == "create_bot_final":
        await create_bot_from_config(query, context)

    elif query.data == "edit_bot_config":
        # Allow user to go back and edit
        await show_bot_name_selection(query, context)

    elif query.data == "create_bot_cancel":
        # Cancel bot creation and clear context
        context.user_data.clear()
        await query.message.reply_text(
            "❌ Bot creation cancelled.\n\n"
            "Use /create_bot to start again when you're ready."
        )

    elif query.data == "confirm_delete_account":
        # Route to account deletion handler
        await confirm_delete_account(query, context)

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

        await query.message.reply_text(
            "⚠️ <b>Confirm Bot Deletion</b>\n\n"
            "Are you sure you want to delete this bot?\n\n"
            "<b>This action cannot be undone!</b>",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )

    elif query.data.startswith("confirm_del_bot_"):
        bot_id = query.data.split("_")[3]
        await delete_bot(query, context, bot_id)

    # removed edit bot flow

    elif query.data.startswith("activate_bot_"):
        bot_id = query.data.split("_")[2]
        await activate_bot(query, context, bot_id)

    elif query.data.startswith("deactivate_bot_"):
        bot_id = query.data.split("_")[2]
        await deactivate_bot(query, context, bot_id)

    elif query.data.startswith("delete_bot_"):
        bot_id = query.data.split("_")[2]
        await delete_bot(query, context, bot_id)

    elif query.data == "init_bot_with_keys":
        pending_init = context.user_data.get("pending_bot_init", {})
        bot_id = pending_init.get("bot_id")

        # If bot_id not available, try to get the most recently created bot
        if not bot_id:
            user_id = query.from_user.id
            user_data = api_client.get_user(user_id)
            if user_data and not user_data.get("error"):
                user_uuid = user_data.get("user_id")
                bots_response = api_client.get_user_bots(str(user_uuid))
                bots = bots_response if isinstance(bots_response, list) else []
                if bots:
                    # Get the most recently created bot (last in the list)
                    bot_id = bots[-1]["bot_id"]
                    logger.info(f"Using most recently created bot_id: {bot_id}")

        # Also store bot_id directly for easier access
        if bot_id:
            context.user_data["bot_id"] = bot_id
        await initialize_bot_from_bots_list(query, context, bot_id)

    elif query.data.startswith("initialize_bot_"):
        try:
            bot_id = query.data.split("_")[2]
            await initialize_bot_from_bots_list(query, context, bot_id)
        except Exception as e:
            logger.error(f"Error initializing bot {bot_id}: {e}", exc_info=True)
            await query.message.reply_text(
                "❌ <b>Bot Initialization Failed</b>\n\n"
                "An error occurred while initializing your bot.\n\n"
                "Please try again or contact support.",
                parse_mode="HTML",
            )

    elif query.data == "start_delete_account":
        await show_delete_account_confirmation(query, context)

    elif query.data == "confirm_delete_account":
        await confirm_delete_account(query, context)


async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle text input for bot configuration."""
    user = update.effective_user
    current_step = context.user_data.get("bot_config_step")

    if current_step == "name_custom":
        # Validate and store custom bot name
        bot_name = update.message.text.strip()

        if len(bot_name) > 50:
            await update.message.reply_text(
                "❌ Bot name is too long! Please keep it under 50 characters.\n\n"
                "Please enter a shorter name:",
                parse_mode="HTML",
            )
            return

        if len(bot_name) < 1:
            await update.message.reply_text(
                "❌ Please enter a valid bot name:", parse_mode="HTML"
            )
            return

        # Store name and move to exchange selection
        context.user_data["bot_config"]["name"] = bot_name
        context.user_data["bot_config_step"] = None

        class FakeQuery:
            def __init__(self, message):
                self.message = message

        fake_query = FakeQuery(update.message)
        await show_exchange_selection(fake_query, context)

    elif current_step == "token_custom":
        # Validate and store custom token
        message_text = update.message.text.strip().upper()

        if len(message_text) > 10:
            await update.message.reply_text(
                "❌ Token symbol is too long! Please keep it under 10 characters.\n\n"
                "Please enter a shorter token symbol:",
                parse_mode="HTML",
            )
            return

        if len(message_text) < 1:
            await update.message.reply_text(
                "❌ Please enter a valid token symbol:", parse_mode="HTML"
            )
            return

        # Store token and move to size selection
        context.user_data["bot_config"]["token"] = message_text
        context.user_data["bot_config_step"] = None

        class FakeQuery:
            def __init__(self, message):
                self.message = message

        fake_query = FakeQuery(update.message)
        await show_size_selection(fake_query, context)

    elif current_step == "size_custom":
        # Validate and store custom size
        try:
            size = float(update.message.text.strip())
            if size <= 0:
                raise ValueError("Size must be positive")

            if size > 1000000:  # Reasonable upper limit
                await update.message.reply_text(
                    "❌ Size is too large! Please enter a smaller amount.\n\n"
                    "Please enter a valid size:",
                    parse_mode="HTML",
                )
                return

        except ValueError:
            await update.message.reply_text(
                "❌ Please enter a valid number for size:\n\n"
                "Examples: 100, 1000.50, 50000",
                parse_mode="HTML",
            )
            return

        # Store size and move to leverage selection
        context.user_data["bot_config"]["size"] = str(size)
        context.user_data["bot_config_step"] = None

        class FakeQuery:
            def __init__(self, message):
                self.message = message

        fake_query = FakeQuery(update.message)
        await show_leverage_selection(fake_query, context)

    elif current_step == "leverage_custom":
        # Validate and store custom leverage
        try:
            leverage = int(update.message.text.strip())
            if leverage < 1 or leverage > 100:
                raise ValueError("Leverage must be between 1 and 100")

        except ValueError:
            await update.message.reply_text(
                "❌ Please enter a valid leverage (1-100):\n\nExamples: 1, 5, 10, 25",
                parse_mode="HTML",
            )
            return

        # Store leverage and show summary
        context.user_data["bot_config"]["leverage"] = f"{leverage}x"
        context.user_data["bot_config_step"] = None

        class FakeQuery:
            def __init__(self, message):
                self.message = message

        fake_query = FakeQuery(update.message)
        await show_configuration_summary(fake_query, context)

    return


# Bot Configuration Step Functions
async def show_bot_name_selection(query, context):
    """Show bot name selection with predefined options"""
    try:
        logger.info("Starting show_bot_name_selection")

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
                    [
                        InlineKeyboardButton(
                            f"✏️ {name}", callback_data=f"bot_name_custom"
                        )
                    ]
                )
            else:
                keyboard.append(
                    [InlineKeyboardButton(f"🤖 {name}", callback_data=f"bot_name_{i}")]
                )

        keyboard.append(
            [InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel")]
        )
        reply_markup = InlineKeyboardMarkup(keyboard)
        logger.info("Created keyboard for bot name selection")

        # Handle wallet display for editing vs new creation
        selected_wallet = context.user_data.get("selected_wallet", {})
        wallet_name = selected_wallet.get("name", "Unknown")
        wallet_id = selected_wallet.get("wallet_id", "Unknown")
        wallet_display = f"Selected Wallet: <b>{wallet_name}</b> (<code>{str(wallet_id)[:8]}...</code>)"
        logger.info(f"Wallet display: {wallet_display}")

        await query.message.reply_text(
            f"🤖 <b>Bot Configuration - Step 1/5</b>\n\n"
            f"{wallet_display}\n\n"
            f"Choose a name for your bot:\n\n"
            f"<i>Select from popular options or choose custom to enter your own name.</i>",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        logger.info("Bot name selection message sent successfully")

    except Exception as e:
        logger.error(f"Error in show_bot_name_selection: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred while setting up bot creation. Please try again with /create_bot.",
            parse_mode="HTML",
        )


# Removed old exchange selection - now handled in simplified create_bot_from_callback
async def show_exchange_selection(query, context):
    """Legacy function - redirects to simplified flow"""
    await query.message.reply_text(
        f"❌ This configuration flow is deprecated.\n\n"
        f"Please use /create_bot for the simplified bot creation process."
    )


# Removed old token selection - now ETH is fixed
async def show_token_selection(query, context):
    """Legacy function - redirects to simplified flow"""
    await query.message.reply_text(
        f"❌ This configuration flow is deprecated.\n\n"
        f"Please use /create_bot for the simplified bot creation process."
    )


# Removed old size selection - now handled automatically based on wallet balance
async def show_size_selection(query, context):
    """Legacy function - redirects to simplified flow"""
    await query.message.reply_text(
        f"❌ This configuration flow is deprecated.\n\n"
        f"Please use /create_bot for the simplified bot creation process."
    )


# Removed old leverage selection - now fixed at 4x
async def show_leverage_selection(query, context):
    """Legacy function - redirects to simplified flow"""
    await query.message.reply_text(
        f"❌ This configuration flow is deprecated.\n\n"
        f"Please use /create_bot for the simplified bot creation process."
    )


# Removed old configuration summary - now handled in simplified create_bot_from_callback
async def show_configuration_summary(query, context):
    """Legacy function - redirects to simplified flow"""
    await query.message.reply_text(
        f"❌ This configuration flow is deprecated.\n\n"
        f"Please use /create_bot for the simplified bot creation process."
    )


# Removed old create_bot_from_config - replaced with simplified version above
async def create_bot_from_config(query, context):
    """Legacy function - redirects to simplified flow"""
    # This function is deprecated, use the simplified create_bot_from_callback instead
    await query.message.reply_text(
        f"❌ This bot creation flow is deprecated.\n\n"
        f"Please use /create_bot for the simplified bot creation process."
    )
    user = query.from_user
    config = context.user_data.get("bot_config", {})
    logger.info(f"Config to create bot from {config}")
    selected_wallet = context.user_data.get("selected_wallet")
    logger.info(f"Selected wallet data: {selected_wallet}")

    if not config:
        # Try to restore configuration from context if it exists
        if "bot_config" in context.user_data:
            config = context.user_data["bot_config"]
            logger.info(f"Restored bot config from context: {config}")
        else:
            await query.message.reply_text(
                f"❌ Bot configuration missing. Please start over with /create_bot."
            )
            return

    if (
        not selected_wallet
        or not selected_wallet.get("wallet_id")
        or selected_wallet.get("wallet_id") == "unknown"
    ):
        # Try to restore wallet from available_wallets if it exists
        available_wallets = context.user_data.get("available_wallets", [])
        if available_wallets and len(available_wallets) > 0:
            # Use the first available wallet as fallback
            selected_wallet = available_wallets[0]
            context.user_data["selected_wallet"] = selected_wallet
            logger.info(f"Restored wallet from available wallets: {selected_wallet}")
        else:
            await query.message.reply_text(
                f"❌ Wallet information missing. Please start over with /create_bot to select a wallet."
            )
            return

    try:
        # Validate all required fields
        required_fields = ["name", "exchange", "token", "size", "leverage"]
        missing_fields = [field for field in required_fields if not config.get(field)]

        if missing_fields:
            await query.message.reply_text(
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
            await query.message.reply_text(
                f"❌ Invalid size or leverage values. Please start over with /create_bot."
            )
            return

        # Create bot data
        # Convert wallet_id to UUID if it's a string, then back to string for API
        wallet_id = selected_wallet["wallet_id"]
        if isinstance(wallet_id, str):
            import uuid

            try:
                # Validate it's a proper UUID format
                uuid_obj = uuid.UUID(wallet_id)
                wallet_id = str(
                    uuid_obj
                )  # Convert back to string for JSON serialization
            except ValueError:
                await query.message.reply_text(
                    f"❌ Invalid wallet ID format. Please try again with /create_bot."
                )
                return

        bot_data = {
            "name": config["name"],
            "wallet_id": wallet_id,
            "exchange": config["exchange"],  # Already properly formatted
            "token": config["token"].upper(),
            "size": size,
            "leverage": leverage,
            "meta_data": {"created_via": "telegram_bot", "telegram_user_id": user.id},
        }

        # Debug: Check for any UUID objects in bot_data
        logger.info(f"Bot data before API call: {bot_data}")
        for key, value in bot_data.items():
            logger.info(f"  {key}: {type(value)} = {value}")
            if hasattr(value, "__class__") and "UUID" in str(value.__class__):
                logger.error(f"Found UUID object in {key}: {value}")

        # Get user info
        user_response = api_client.get_user_by_telegram_id(user.id)
        if not user_response or user_response.get("error"):
            await query.message.reply_text(
                f"❌ {user.first_name}, user not found. Please try again."
            )
            return

        # Show loading message
        await query.message.reply_text(
            f"🤖 <b>Creating Your Bot...</b>\n\n"
            f"Please wait while we create your trading bot.\n\n"
            f"This may take a few moments...",
            parse_mode="HTML",
        )

        # Create bot via API
        try:
            result = api_client.create_bot(bot_data)
            logger.info(f"Create bot API response: {result}")
        except Exception as e:
            logger.error(f"Error creating bot: {e}")
            await query.message.reply_text(
                f"❌ <b>Bot Creation Failed</b>\n\n"
                f"An error occurred while creating your bot: {str(e)}\n\n"
                f"Please try again later.",
                parse_mode="HTML",
            )
            return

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
                await query.message.reply_text(
                    f"❌ {user.first_name}, user not found. Please try again."
                )
                return

            user_id = user_response["user_id"]

            # Get user's wallet keys
            user_keys_response = api_client.get_user_keys(user_id)
            if not user_keys_response or user_keys_response.get("error"):
                await query.message.reply_text(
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
                await query.message.reply_text(
                    f"❌ <b>Wallet not found in your account</b>\n\n"
                    f"Please select a different wallet or create a new one.",
                    parse_mode="HTML",
                )
                return

            # Extract private and public keys from wallet data
            private_key = wallet_data.get("private_key")
            public_key = wallet_data.get("public_key")

            if not private_key or not public_key:
                await query.message.reply_text(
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

            await query.message.reply_text(
                f"✅ <b>Bot Created Successfully!</b>\n\n"
                f"🤖 <b>Name:</b> {config['name']}\n"
                f"🏢 <b>Exchange:</b> {config['exchange']}\n"
                f"💰 <b>Token:</b> {config['token'].upper()}\n"
                f"📊 <b>Size:</b> ${size}\n"
                f"⚡ <b>Leverage:</b> {leverage}x\n"
                f"<b>Wallet (name):</b> <code>{str(selected_wallet['name'])}</code>\n\n"
                f"<b>Wallet (Address):</b> <code>{str(selected_wallet['public_key'])}</code>\n\n"
                f"💸 <b>STEP 1: ADD FUNDS TO YOUR WALLET</b>\n\n"
                f"Before you can initialize your bot, you <b>MUST</b> add funds to your wallet:\n"
                f"• Minimum USDC: <b>${size}</b>\n"
                f"• Gas fees (ETH): <b>~0.001 ETH</b>\n\n"
                f"Send funds to this wallet address:\n"
                f"<code>{str(selected_wallet['public_key'])}</code>\n\n"
                f"⚠️ <b>IMPORTANT:</b> Once you've added funds, click the button below to initialize your bot.\n\n"
                f"<b>⚠️ SECURITY WARNING:</b>\n"
                f"Your private key is sensitive data. Never share it with anyone!",
                reply_markup=reply_markup,
                parse_mode="HTML",
            )

            # Clear configuration data only on successful bot creation
            context.user_data.pop("bot_config", None)
            context.user_data.pop("bot_config_step", None)
            context.user_data.pop("selected_wallet", None)
        else:
            error_detail = (
                result.get("detail", "Unknown error") if result else "No response"
            )
            await query.message.reply_text(
                f"❌ <b>Failed to Create Bot</b>\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again later or contact support."
            )

        # Clear configuration data only on success
        # Don't clear on error to allow retry

    except Exception as e:
        logger.error(f"Error in create_bot_from_config: {e}")
        await query.message.reply_text(
            f"❌ An error occurred while creating your bot.\n\n"
            f"Please try again later or contact support."
        )


# Helper to start wallet deletion flow from inline button
async def show_delete_wallet_selection(query, context):
    """List wallets for deletion (callback flow)."""
    user = query.from_user

    # Get user data
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_id = user_data.get("user_id")
    wallets_response = api_client.get_user_wallets(user_id) if user_id else None

    if not wallets_response or wallets_response.get("error"):
        await query.message.reply_text(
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

        await query.message.reply_text(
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

    await query.message.reply_text(
        f"🗑️ <b>Delete Wallet</b>\n\n"
        f"{user.first_name}, select a wallet to delete:\n\n"
        f"<b>⚠️ Warning:</b> This action cannot be undone!",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def show_delete_options(query, context):
    """Show delete options menu (callback flow)."""
    user = query.from_user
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
            InlineKeyboardButton("❌ Cancel", callback_data="delete_wallet_cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(
        f"🗑️ <b>Delete Options</b>\n\n"
        f"{user.first_name}, what would you like to delete?\n\n"
        f"<b>⚠️ Warning:</b> These actions cannot be undone!",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def show_delete_bot_selection(query, context):
    """List bots for deletion (callback flow)."""
    user = query.from_user

    # Get user data to get the proper UUID
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    if not user_uuid:
        await query.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID."
        )
        return

    bots_response = api_client.get_user_bots(user_uuid)

    if not bots_response or (
        isinstance(bots_response, dict) and bots_response.get("error")
    ):
        await query.message.reply_text(
            "❌ Unable to retrieve your bots. Please try again later."
        )
        return

    bots = bots_response if isinstance(bots_response, list) else []

    if not bots:
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton("🤖 My Bots", callback_data="start_bots"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text(
            f"🤖 <b>Delete Bot</b>\n\n"
            f"{user.first_name}, you don't have any bots to delete.",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Create keyboard for bot selection
    keyboard = []
    for bot in bots:
        bot_id = bot.get("bot_id") or bot.get("id")
        bot_name = bot.get("name", "Unnamed Bot")
        if bot_id is None:
            continue
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"🗑️ {bot_name}",
                    callback_data=f"del_bot_{bot_id}",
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

    await query.message.reply_text(
        f"🤖 <b>Delete Bot</b>\n\n"
        f"Select a bot to delete:\n\n"
        f"<b>⚠️ Warning:</b> This action cannot be undone!",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


# Helper functions
async def show_wallets_dashboard(query, context):
    """Show wallets dashboard"""
    user = query.from_user

    # Get user data
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_id = str(user_data.get("user_id")) if user_data.get("user_id") else None
    wallets_response = api_client.get_user_wallets(user_id) if user_id else None

    if not wallets_response or wallets_response.get("error"):
        await query.message.reply_text(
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
                InlineKeyboardButton(
                    "👤 Account Settings", callback_data="start_manage_account"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text(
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
        user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
        bot_response = api_client.get_user_bots(user_uuid) if user_uuid else None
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
            InlineKeyboardButton(
                "🗑️ Delete Wallet", callback_data="start_delete_wallet"
            ),
            InlineKeyboardButton("🤖 Create Bot", callback_data="start_create_bot"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(
        wallets_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def show_bots_dashboard(query, context):
    """Show bots dashboard"""
    user = query.from_user

    # Get user data to get the proper UUID
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            f"❌ {user.first_name}, you need to register first. Use /start to begin."
        )
        return

    user_uuid = str(user_data.get("user_id")) if user_data.get("user_id") else None
    if not user_uuid:
        await query.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID."
        )
        return

    bots = api_client.get_user_bots(user_uuid)

    # Handle error responses
    if isinstance(bots, dict) and bots.get("error"):
        await query.message.reply_text(
            "❌ Could not retrieve your bots. Please try again later."
        )
        return

    # Handle empty response or no bots
    if not bots or (isinstance(bots, list) and len(bots) == 0):
        keyboard = [
            [
                InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
                InlineKeyboardButton("➕ Create Bot", callback_data="start_create_bot"),
            ],
            [
                InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
                InlineKeyboardButton(
                    "👤 Account Settings", callback_data="start_manage_account"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text(
            f"🤖 <b>Your Bots</b>\n\n"
            f"You don't have any bots yet. Use /create_bot to create one.",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        return

    # Handle both list and dict responses
    bot_list = bots if isinstance(bots, list) else bots.get("data", [])

    # Send each bot with its own action buttons (consistent with /bots)
    for bot in bot_list:
        wallets_response = api_client.get_user_wallets(user_uuid)
        wallet = wallets_response["wallets"][0]
        wallet_address = wallet.get("public_key")
        exchange = bot.get("exchange").lower()
        dashboard_url = f"{DASHBOARD_BASE_URL}?wallet={wallet_address}&exchange={exchange}"
        # Ensure proper boolean conversion for bot status
        def str_to_bool(value):
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                return value.lower() in ('true', '1', 'yes', 'on')
            return bool(value)

        bot_initialized = str_to_bool(bot.get("is_initialized"))
        bot_active = str_to_bool(bot.get("is_active"))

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
• Required: ${bot.get("size", "N/A")} USDC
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

        await query.message.reply_text(
            bot_info, reply_markup=reply_markup, parse_mode="HTML"
        )


async def create_wallet_from_callback(query, context):
    """Create wallet from callback"""
    user = query.from_user

    # Get user data first
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            f"❌ {user.first_name}, you need to be registered first.\n\n"
            "Use /start to create an account.",
            parse_mode="HTML",
        )
        return

    user_id = user_data.get("user_id")
    if not user_id:
        await query.message.reply_text(
            f"❌ {user.first_name}, unable to get your user ID.\n\n"
            "Please try again later or contact support.",
            parse_mode="HTML",
        )
        return

    # Create wallet data with ETH wallet name
    wallet_name = "Etherium Wallet"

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
    await query.message.reply_text(
        f"💼 <b>Creating New Wallet...</b>\n\n"
        f"{user.first_name}, creating your wallet: <b>{wallet_name}</b>\n\n"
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
        await query.message.reply_text(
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

<b>What's next?</b>
• Create a trading bot with this wallet
"""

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

    await query.message.reply_text(
        success_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def create_bot_from_callback(query, context):
    """Simplified bot creation - only requires exchange selection"""
    user = query.from_user

    # Get user info
    user_response = api_client.get_user_by_telegram_id(user.id)
    if not user_response or user_response.get("error"):
        await query.message.reply_text(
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
        await query.message.reply_text(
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
        await query.message.reply_text(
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
        # User already has a bot - show management options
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
        wallets_response = api_client.get_user_wallets(user_id)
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
            primary_action = InlineKeyboardButton(
                "🔑 Initialize Bot", callback_data=f"initialize_bot_{bot['bot_id']}"
            )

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

        await query.message.reply_text(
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

    await query.message.reply_text(
        f"✅ <b>Wallet:</b> {wallet['name']}\n\n"
        f"🔄 <b>Step 1/2: Choose Exchange</b>\n\n"
        f"Which exchange would you like to run your ETH bot on?\n\n"
        f"<b>📋 Bot Configuration:</b>\n"
        f"• Token: ETH\n"
        f"• Leverage: Selectable (1x-20x)\n",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def select_bot_exchange(query, context, exchange):
    """Handle exchange selection and ask for leverage"""
    user = query.from_user
    config = context.user_data.get("bot_config", {})
    selected_wallet = context.user_data.get("selected_wallet")

    if not selected_wallet:
        await query.message.reply_text(
            f"❌ Wallet information missing. Please start over with /create_bot."
        )
        return

    # Store exchange in config (preserve proper capitalization for API validation)
    config["exchange"] = exchange
    context.user_data["bot_config"] = config
    context.user_data["bot_config_step"] = "leverage"

    # Ask for leverage selection
    keyboard = [
        [
            InlineKeyboardButton("1x", callback_data="bot_leverage_1"),
            InlineKeyboardButton("2x", callback_data="bot_leverage_2"),
            InlineKeyboardButton("4x", callback_data="bot_leverage_4"),
        ],
        [
            InlineKeyboardButton("5x", callback_data="bot_leverage_5"),
            InlineKeyboardButton("10x", callback_data="bot_leverage_10"),
            InlineKeyboardButton("20x", callback_data="bot_leverage_20"),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(
        f"✅ <b>Exchange:</b> {exchange}\n\n"
        f"🔄 <b>Step 2/2: Choose Leverage</b>\n\n"
        f"Select your leverage multiplier:\n\n"
        f"<b>📋 Bot Configuration:</b>\n"
        f"• Token: ETH\n"
        f"• Leverage: Selectable (1x-20x)\n",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def select_bot_leverage(query, context, leverage):
    """Handle leverage selection and create the bot"""
    user = query.from_user
    config = context.user_data.get("bot_config", {})
    selected_wallet = context.user_data.get("selected_wallet")

    if not selected_wallet:
        await query.message.reply_text(
            f"❌ Wallet information missing. Please start over with /create_bot."
        )
        return

    # Store leverage in config
    config["leverage"] = leverage
    context.user_data["bot_config"] = config

    # Create bot with configuration
    try:
        # Set default values
        import uuid

        bot_data = {
            "name": "Ethereum Trading Bot",  # Default name
            "wallet_id": str(selected_wallet["wallet_id"]),  # Convert UUID to string
            "exchange": config["exchange"],
            "token": "ETH",  # Fixed token
            "size": 40, # Just for testing (Will be reverted to 100 ro any amount after),
            "leverage": leverage,
            "meta_data": {"created_via": "telegram_bot", "telegram_user_id": user.id},
        }

        result = api_client.create_bot(bot_data)

        # Add initialization button
        dashboard_url = f"{DASHBOARD_BASE_URL}?wallet={selected_wallet['public_key']}&exchange={config['exchange']}"
        keyboard = [
            [
                InlineKeyboardButton(
                    "🚀 Initialize Bot", callback_data="init_bot_with_keys"
                )
            ],
            [
                 InlineKeyboardButton("🚀 Go to Dashboard", url=dashboard_url),
            ],
            [InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel")],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if result and not result.get("error"):
            # Store bot_id for initialization
            bot_id = result.get("bot_id")
            if bot_id:
                context.user_data["pending_bot_init"] = {"bot_id": bot_id}
            else:
                # If bot_id not in response, we'll get it from user's bots
                logger.warning("Bot creation response doesn't contain bot_id")

            # Bot created successfully
            await query.message.reply_text(
                f"✅ <b>Bot Created Successfully!</b>\n\n"
                f"🤖 <b>Name:</b> {bot_data['name']}\n"
                f"🏢 <b>Exchange:</b> {config['exchange']}\n"
                f"💰 <b>Token:</b> ETH\n"
                f"📊 <b>Size:</b> ${bot_data['size']}\n"
                f"⚡ <b>Leverage:</b> {leverage}x\n"
                f"<b>Wallet:</b> <code>{str(selected_wallet['name'])}</code>\n\n"
                f"💸 <b>Next Step: Add Funds & Initialize</b>\n\n"
                f"Add funds to your wallet and then initialize your bot:\n"
                f"<code>{selected_wallet['public_key']}</code>\n\n"
                f"<b>Required:</b>\n"
                f"• USDC: ${bot_data['size']}\n"
                f"• ETH (gas): ~0.001 ETH",
                parse_mode="HTML",
                reply_markup=reply_markup,
            )

            # Clear configuration data
            context.user_data.pop("bot_config", None)
            context.user_data.pop("bot_config_step", None)
            context.user_data.pop("selected_wallet", None)
        else:
            error_detail = (
                result.get("detail", "Unknown error") if result else "No response"
            )
            await query.message.reply_text(
                f"❌ <b>Failed to Create Bot</b>\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again or contact support."
            )

    except Exception as e:
        logger.error(f"Error creating bot: {str(e)}")
        await query.message.reply_text(
            f"❌ <b>Error Creating Bot</b>\n\n"
            f"An unexpected error occurred. Please try again later."
        )


async def show_account_management(query, context):
    """Show account management"""
    user = query.from_user

    # Get user data to show profile information
    user_data = api_client.get_user(user.id)

    if user_data and not user_data.get("error"):
        # Get user's wallet and bot counts
        user_id = str(user_data.get("user_id")) if user_data.get("user_id") else None
        wallets_response = api_client.get_user_wallets(user_id) if user_id else None
        bots_response = api_client.get_user_bots(user_id) if user_id else None

        wallet_count = 0
        bot_count = 0

        if wallets_response and not wallets_response.get("error"):
            wallet_count = wallets_response.get("total", 0)

        if bots_response and isinstance(bots_response, list):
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
                InlineKeyboardButton(
                    "👤 Delete Account", callback_data="start_delete_account"
                ),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.message.reply_text(
            profile_text, reply_markup=reply_markup, parse_mode="HTML"
        )

    else:
        await query.message.reply_text(
            f"❌ {user.first_name}, unable to retrieve your profile information.\n\n"
            "Please try again later or contact support.",
            parse_mode="HTML",
        )


async def activate_bot(query, context, bot_id):
    """Activate a bot"""
    response = api_client.update_bot_status(
        "", bot_id, True
    )  # user_id not needed for activation
    keyboard = [
        [
            InlineKeyboardButton(
                "main menu",
                callback_data="start_over",
            ),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if response and not response.get("error"):
        await query.message.reply_text(
            "Bot activated successfully.", reply_markup=reply_markup, parse_mode="HTML"
        )
    else:
        await query.message.reply_text(
            "Failed to activate bot.", reply_markup=reply_markup, parse_mode="HTML"
        )


async def deactivate_bot(query, context, bot_id):
    """Deactivate a bot"""
    response = api_client.update_bot_status(
        "", bot_id, False
    )  # user_id not needed for deactivation

    keyboard = [
        [
            InlineKeyboardButton(
                "main menu",
                callback_data="start_over",
            ),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if response and not response.get("error"):
        await query.message.reply_text(
            "Bot deactivated successfully.",
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
    else:
        await query.message.reply_text(
            "Failed to deactivate bot.", reply_markup=reply_markup, parse_mode="HTML"
        )


async def delete_bot(query, context, bot_id):
    """Delete a bot"""
    response = api_client.delete_bot(bot_id)
    keyboard = [
        [
            InlineKeyboardButton(
                "main menu",
                callback_data="start_over",
            ),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if response and not response.get("error"):
        await query.message.reply_text(
            "Bot deleted successfully.", reply_markup=reply_markup, parse_mode="HTML"
        )
    else:
        await query.message.reply_text(
            "Failed to delete bot.", reply_markup=reply_markup, parse_mode="HTML"
        )


async def initialize_bot_from_bots_list(query, context, bot_id=None):
    """Initialize bot from bots list or creation flow"""
    try:
        user_id = query.from_user.id

        # Handle different initialization scenarios
        if bot_id:
            # Initialize existing bot - need to get wallet_id from bot data
            # First get the user's UUID from the API
            try:
                user_data = api_client.get_user(user_id)
                if not user_data or user_data.get("error"):
                    await query.message.reply_text(
                        "❌ Failed to get user information for bot initialization.",
                        parse_mode="HTML",
                    )
                    return

                user_uuid = user_data.get("user_id")
                if not user_uuid:
                    await query.message.reply_text(
                        "❌ User ID not found for bot initialization.",
                        parse_mode="HTML",
                    )
                    return

                bot_response = api_client.get_user_bots(str(user_uuid))
            except Exception as e:
                logger.error(f"Error getting user/bots data for bot {bot_id}: {e}")
                await query.message.reply_text(
                    "❌ <b>Bot Initialization Failed</b>\n\n"
                    "Failed to retrieve account information. Please try again.",
                    parse_mode="HTML",
                )
                return
            if not bot_response or (
                isinstance(bot_response, dict) and bot_response.get("error")
            ):
                await query.message.reply_text(
                    "❌ Failed to get bot information for initialization.",
                    parse_mode="HTML",
                )
                return

            target_bot = None
            for bot in bot_response:
                if str(bot.get("bot_id")) == str(bot_id):
                    target_bot = bot
                    break

            if not target_bot:
                await query.message.reply_text(
                    "❌ Bot not found in your account.",
                    parse_mode="HTML",
                )
                return

            wallet_id = target_bot.get("wallet_id")
        else:
            # Initialize from creation flow - use selected_wallet_id from context
            wallet_id = context.user_data.get("selected_wallet_id")

        if not wallet_id:
            await query.message.reply_text(
                "❌ No wallet selected for bot initialization.",
                parse_mode="HTML",
            )
            return

        # Fetch wallet keys from your API using user's UUID
        wallet_keys = api_client.get_user_keys(str(user_uuid))
        if not wallet_keys or wallet_keys.get("error"):
            await query.message.reply_text(
                "❌ Failed to get wallet keys for initialization.",
                parse_mode="HTML",
            )
            return

        # Find the selected wallet in the user's wallets
        selected_wallet_id = str(wallet_id)
        wallet_data = None
        for wallet in wallet_keys.get("wallets", []):
            if str(wallet["wallet_id"]) == selected_wallet_id:
                wallet_data = wallet
                break

        if not wallet_data:
            await query.message.reply_text(
                "❌ Wallet not found in your account.",
                parse_mode="HTML",
            )
            return

        # Extract private and public keys from wallet data
        private_key = wallet_data.get("private_key")
        public_key = wallet_data.get("public_key")

        if not private_key or not public_key:
            await query.message.reply_text(
                "❌ Wallet keys not found.",
                parse_mode="HTML",
            )
            return

        # Store keys for initialization
        context.user_data["private_key"] = private_key
        context.user_data["public_key"] = public_key

        await query.message.reply_text(
            "🤖 <b>Initializing Bot...</b>\n\n"
            "Bot is being initialized with your wallet keys...\n\n"
            "This process may take a few moments.",
            parse_mode="HTML",
        )

        # Call the actual bot initialization API
        try:
            init_response = api_client.initialize_bot(
                str(bot_id) if bot_id else context.user_data.get("bot_id")
            )
        except Exception as api_error:
            logger.error(f"API call failed for bot initialization: {api_error}")
            keyboard = [
                [
                    InlineKeyboardButton(
                        "main menu",
                        callback_data="start_over",
                    ),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(
                "❌ <b>Bot Initialization Failed</b>\n\n"
                "Failed to connect to the server. Please try again later.",
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
            return

        if not init_response:
            keyboard = [
                [
                    InlineKeyboardButton(
                        "main menu",
                        callback_data="start_over",
                    ),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(
                "❌ <b>Bot Initialization Failed</b>\n\n"
                "No response received from server. Please try again later.",
                parse_mode="HTML",
                reply_markup=reply_markup,
            )
            return

        if not init_response.get("error"):
            # Check if the response indicates success
            if init_response.get("success"):
                success_message = "✅ <b>Bot Initialized Successfully!</b>\n\n"
                success_message += "Your bot is now active and ready to trade!\n\n"

                # Show AUM if available
                user_aum = init_response.get("user_aum")
                if user_aum is not None:
                    success_message += f"💰 <b>Your Total AUM:</b> ${user_aum:,.2f}\n\n"

                success_message += "<b>Next Steps:</b>\n"
                success_message += "• Monitor your bot's performance\n"
                success_message += "• Check the exchange for trading activity\n"
                success_message += "• Use /bots to manage your bots"

                await query.message.reply_text(success_message, parse_mode="HTML")

                # Clear temporary data
                context.user_data.pop("private_key", None)
                context.user_data.pop("public_key", None)
                context.user_data.pop("bot_id", None)

            # Check if upfront fee is required
            elif init_response.get("requires_upfront_fee"):
                fee_amount = init_response.get("upfront_fee_amount", 45.0)
                user_aum = init_response.get("user_aum", 0)

                fee_message = f"💳 <b>Upfront Fee Required</b>\n\n"
                fee_message += f"Your current AUM: <b>${user_aum:,.2f}</b>\n"
                fee_message += f"Minimum AUM threshold: <b>$3,000</b>\n\n"
                fee_message += (
                    f"Since your AUM is below $3,000 and this is not your first bot, "
                )
                fee_message += f"we require an upfront fee of <b>${fee_amount}</b> before initialization.\n\n"
                fee_message += f"<b>Payment Options:</b>\n"
                fee_message += f"• Send <b>${fee_amount} USDC</b> to your wallet\n"
                fee_message += f"• Contact support for alternative payment methods\n\n"
                fee_message += f"<b>Wallet Address:</b>\n"
                fee_message += (
                    f"<code>{context.user_data.get('public_key', 'N/A')}</code>\n\n"
                )
                fee_message += (
                    f"Once payment is confirmed, you can retry initialization."
                )

                keyboard = [
                    [
                        InlineKeyboardButton(
                            "🔄 Retry Initialization",
                            callback_data=f"initialize_bot_{context.user_data.get('bot_id')}",
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            "❌ Cancel", callback_data="create_bot_cancel"
                        )
                    ],
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)

                await query.message.reply_text(
                    fee_message, reply_markup=reply_markup, parse_mode="HTML"
                )
            else:
                keyboard = [
                    [
                        InlineKeyboardButton(
                            "main menu",
                            callback_data="start_over",
                        ),
                    ],
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                # Handle other initialization failures
                error_detail = init_response.get("message", "Unknown error")
                await query.message.reply_text(
                    f"❌ <b>Bot Initialization Failed</b>\n\n"
                    f"Error: {error_detail}\n\n"
                    f"Please try again or contact support.",
                    parse_mode="HTML",
                    reply_markup=reply_markup,
                )

        else:
            error_detail = (
                init_response.get("detail", "Unknown error")
                if init_response
                else "No response"
            )
            keyboard = [
                [
                    InlineKeyboardButton(
                        "main menu",
                        callback_data="start_over",
                    ),
                ],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.reply_text(
                f"❌ <b>Bot Initialization Failed</b>\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again or contact support.",
                parse_mode="HTML",
                reply_markup=reply_markup,
            )

    except Exception as e:
        logger.error(f"Error in initialize_bot_from_bots_list: {e}", exc_info=True)
        try:
            await query.message.reply_text(
                "❌ <b>Bot Initialization Failed</b>\n\n"
                "An unexpected error occurred during bot initialization.\n\n"
                "Please try again or contact support.",
                parse_mode="HTML",
            )
        except Exception as reply_error:
            logger.error(f"Failed to send error message: {reply_error}")


async def register_user_and_show_main_menu(query, context):
    """Register user and show main menu"""
    user = query.from_user

    # Register user
    user_data = {
        "telegram_id": user.id,
        "enabled": True,
        "subscribed": True,
        "meta_data": {
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "language_code": user.language_code,
            "is_bot": user.is_bot,
        },
    }

    response = api_client.register_user(user_data)
    if response and not response.get("error"):
        # User registered successfully - show main menu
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

        welcome_message = f"""🎉 Great! {user.first_name}, you've successfully signed up for Xtreamly!

<b>By using this bot, you have accepted our Terms and Conditions.</b>

<b>Quick Actions:</b>
• View your wallets and bots
• Create new wallets and trading bots
• Manage your account

• /help - See all available commands

Choose an action below or use the commands directly!"""

        await query.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )
    else:
        await query.message.reply_text(
            f"❌ {user.first_name}, registration failed. Please try again.",
            parse_mode="HTML",
        )


async def show_delete_account_confirmation(query, context):
    """Show delete account confirmation"""
    user = query.from_user

    # Get user's wallet and bot counts for confirmation
    user_data = api_client.get_user(user.id)
    if not user_data or user_data.get("error"):
        await query.message.reply_text(
            f"❌ {user.first_name}, unable to retrieve your account information.\n\n"
            "Please try again later.",
            parse_mode="HTML",
        )
        return

    user_id = str(user_data.get("user_id")) if user_data.get("user_id") else None
    wallets_response = api_client.get_user_wallets(user_id) if user_id else None
    bots_response = api_client.get_user_bots(user_id) if user_id else None

    wallet_count = 0
    bot_count = 0

    if wallets_response and not wallets_response.get("error"):
        wallet_count = wallets_response.get("total", 0)

    if bots_response and isinstance(bots_response, list):
        bot_count = len(bots_response)

    warning_text = f"""⚠️ <b>DELETE ACCOUNT CONFIRMATION</b>

{user.first_name}, you are about to permanently delete your account!

<b>This action will:</b>
• Delete your account and all associated data
• Remove all your wallets ({wallet_count} wallets)
• Delete all your trading bots ({bot_count} bots)
• Erase your profile and settings

<b>⚠️ THIS CANNOT BE UNDONE!</b>

Are you absolutely sure you want to delete your account?"""

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ YES, Delete My Account", callback_data="confirm_delete_account"
            ),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="start_over"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(
        warning_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def confirm_delete_account(query, context):
    """Handle account deletion confirmation"""
    user = query.from_user

    try:
        # Delete user account via API
        response = api_client.delete_user_by_telegram_id(user.id)

        if response and not response.get("error"):
            success_text = f"""✅ <b>Account Deleted Successfully</b>

{user.first_name}, your account has been permanently deleted.

• All your data has been removed
• Your wallets and bots are no longer accessible
• Your account cannot be recovered

Thank you for using Xtreamly Bot!"""

            await query.message.reply_text(success_text, parse_mode="HTML")

            # Clear any stored user data
            context.user_data.clear()

            logger.info(f"Deleted account for user {user.id} ({user.username})")

        else:
            error_detail = (
                response.get("detail", "Unknown error") if response else "No response"
            )
            await query.message.reply_text(
                f"❌ <b>Account Deletion Failed</b>\n\n"
                f"{user.first_name}, unable to delete your account.\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again later or contact support.",
                parse_mode="HTML",
            )

    except Exception as e:
        logger.error(f"Error deleting account for user {user.id}: {e}")
        await query.message.reply_text(
            f"❌ <b>Account Deletion Failed</b>\n\n"
            f"An error occurred while deleting your account.\n\n"
            f"Please try again later or contact support.",
            parse_mode="HTML",
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log Errors caused by Updates."""
    logger.warning('Update "%s" caused error "%s"', update, context.error)


async def fallback_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Fallback for any unmatched callback. Helps diagnose production pattern issues."""
    query = update.callback_query
    try:
        await query.answer()
    except Exception:
        pass
    data = getattr(query, "data", None)
    logger.info(f"[fallback_callback] Received callback data: {data}")
    if data:
        await query.message.reply_text(
            f"⚠️ Unrecognized action: {data}",
            parse_mode="HTML",
        )
