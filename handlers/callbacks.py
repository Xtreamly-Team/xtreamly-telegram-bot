"""
Callback query handlers for the Telegram bot.
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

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

🎉 You're already signed up for Xtreamly!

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

        await query.message.reply_text(
            welcome_message, reply_markup=reply_markup, parse_mode="HTML"
        )

    elif query.data == "start_wallets":
        await show_wallets_dashboard(query, context)
    elif query.data == "start_bots":
        await show_bots_dashboard(query, context)
    elif query.data == "start_create_wallet":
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
        # Show detailed terms
        terms_text = """📋 <b>Terms and Conditions</b>

<b>1. Service Usage:</b>
• This bot provides trading automation tools
• You are responsible for all trading decisions and outcomes
• We do not provide financial advice

<b>2. Risk Warning:</b>
• Trading cryptocurrencies involves substantial risk
• You may lose all your invested capital
• Past performance does not guarantee future results

<b>3. Account Security:</b>
• Keep your private keys secure and never share them
• You are responsible for maintaining account security
• Report any suspicious activity immediately

<b>4. Service Availability:</b>
• We strive for 99.9% uptime but cannot guarantee availability
• Service may be interrupted for maintenance or technical issues

<b>5. Limitation of Liability:</b>
• We are not liable for any trading losses or damages
• Use this service at your own risk

By clicking "I Agree", you acknowledge that you have read and understood these terms."""

        keyboard = [
            [
                InlineKeyboardButton("⬅️ Back", callback_data="consent_back"),
                InlineKeyboardButton("✅ I Agree", callback_data="consent_agree"),
            ],
            [
                InlineKeyboardButton("❌ I Disagree", callback_data="consent_disagree"),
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
                f"Use /wallets to view your remaining wallets.",
                parse_mode="HTML",
            )
            logger.info(f"Deleted wallet {wallet_id} for user {user.id}")
        else:
            error_detail = (
                delete_response.get("detail", "Unknown error")
                if delete_response
                else "No response"
            )
            await query.message.reply_text(
                f"❌ <b>Failed to Delete Wallet</b>\n\n"
                f"{user.first_name}, unable to delete the wallet.\n\n"
                f"Error: {error_detail}\n\n"
                f"Please try again later.",
                parse_mode="HTML",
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

    if query.data.startswith("select_wallet_"):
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
        # Also store bot_id directly for easier access
        if bot_id:
            context.user_data["bot_id"] = bot_id
        await initialize_bot_from_bots_list(query, context, bot_id)

    elif query.data.startswith("init_bot_"):
        bot_id = query.data.split("_")[2]
        await initialize_bot_from_bots_list(query, context, bot_id)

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


async def show_exchange_selection(query, context):
    """Show exchange selection"""
    keyboard = [
        [
            InlineKeyboardButton("HyperLiquid", callback_data="exchange_hyperliquid"),
            InlineKeyboardButton("GMX", callback_data="exchange_gmx"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.reply_text(
        "Select an exchange:", reply_markup=reply_markup, parse_mode="HTML"
    )


async def show_token_selection(query, context):
    """Show token selection with popular options"""
    # Initialize bot_config if it doesn't exist
    if "bot_config" not in context.user_data:
        context.user_data["bot_config"] = {}

    # Popular tokens
    # NOTE: We don't support any tokens other than ETH, BTC and SOL for now
    # tokens = ["ETH", "BTC", "SOL", "AVAX", "MATIC", "ARB", "OP", "Custom Token"]
    tokens = ["ETH", "BTC", "SOL"]

    keyboard = []
    for i, token in enumerate(tokens):
        if token == "Custom Token":
            keyboard.append(
                [InlineKeyboardButton(f"✏️ {token}", callback_data="token_custom")]
            )
        else:
            keyboard.append(
                [InlineKeyboardButton(f"💰 {token}", callback_data=f"token_{i}")]
            )

    keyboard.append(
        [InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel")]
    )
    reply_markup = InlineKeyboardMarkup(keyboard)

    bot_name = context.user_data["bot_config"].get("name", "Unknown")
    exchange = context.user_data["bot_config"].get("exchange", "Unknown")

    await query.message.reply_text(
        f"🤖 <b>Bot Configuration - Step 3/5</b>\n\n"
        f"Bot Name: <b>{bot_name}</b>\n"
        f"Exchange: <b>{exchange}</b>\n\n"
        f"Choose the token to trade:\n\n"
        f"<i>Select from popular tokens or choose custom to enter your own.</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def show_size_selection(query, context):
    """Show position size selection"""
    keyboard = [
        [
            InlineKeyboardButton("10%", callback_data="size_10"),
            InlineKeyboardButton("25%", callback_data="size_25"),
            InlineKeyboardButton("50%", callback_data="size_50"),
        ],
        [
            InlineKeyboardButton("75%", callback_data="size_75"),
            InlineKeyboardButton("100%", callback_data="size_100"),
            InlineKeyboardButton("✏️ Custom", callback_data="size_custom"),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    bot_name = context.user_data["bot_config"].get("name", "Unknown")
    exchange = context.user_data["bot_config"].get("exchange", "Unknown")
    token = context.user_data["bot_config"].get("token", "Unknown")

    await query.message.reply_text(
        f"🤖 <b>Bot Configuration - Step 4/5</b>\n\n"
        f"Bot Name: <b>{bot_name}</b>\n"
        f"Exchange: <b>{exchange}</b>\n"
        f"Token: <b>{token}</b>\n\n"
        f"Choose your position size:\n\n"
        f"<i>Select a percentage or choose custom to enter a specific amount.</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def show_leverage_selection(query, context):
    """Show leverage selection"""
    keyboard = [
        [
            InlineKeyboardButton("1x", callback_data="leverage_1"),
            InlineKeyboardButton("2x", callback_data="leverage_2"),
            InlineKeyboardButton("5x", callback_data="leverage_5"),
        ],
        [
            InlineKeyboardButton("10x", callback_data="leverage_10"),
            InlineKeyboardButton("20x", callback_data="leverage_20"),
            InlineKeyboardButton("✏️ Custom", callback_data="leverage_custom"),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    bot_name = context.user_data["bot_config"].get("name", "Unknown")
    exchange = context.user_data["bot_config"].get("exchange", "Unknown")
    token = context.user_data["bot_config"].get("token", "Unknown")
    size = context.user_data["bot_config"].get("size", "Unknown")

    await query.message.reply_text(
        f"🤖 <b>Bot Configuration - Step 5/5</b>\n\n"
        f"Bot Name: <b>{bot_name}</b>\n"
        f"Exchange: <b>{exchange}</b>\n"
        f"Token: <b>{token}</b>\n"
        f"Size: <b>{size}</b>\n\n"
        f"Choose your leverage:\n\n"
        f"<i>Select a leverage multiplier or choose custom to enter your own.</i>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def show_configuration_summary(query, context):
    """Show final configuration summary for confirmation"""
    bot_config = context.user_data.get("bot_config", {})

    # Debug logging to see what's in bot_config
    logger.info(f"Bot config data: {bot_config}")
    logger.info(f"User data keys: {list(context.user_data.keys())}")

    # Format leverage properly (remove 'x' suffix if present)
    leverage = bot_config.get("leverage", "N/A")
    if leverage != "N/A" and leverage.endswith("x"):
        leverage = leverage[:-1] + "x"  # Keep the x for display

    summary_text = f"""
<b>Bot Configuration Summary:</b>

<b>Name:</b> {bot_config.get("name", "N/A")}
<b>Exchange:</b> {bot_config.get("exchange", "N/A")}
<b>Token:</b> {bot_config.get("token", "N/A")}
<b>Size:</b> {bot_config.get("size", "N/A")}
<b>Leverage:</b> {leverage}
"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Create Bot", callback_data="create_bot_final"),
            InlineKeyboardButton("✏️ Edit", callback_data="edit_bot_config"),
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="create_bot_cancel"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(
        summary_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def create_bot_from_config(query, context):
    """Create bot from the collected configuration"""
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
                f"⚠️ <b>IMPORTANT: Bot Initialization Required</b>\n\n"
                f"To activate your bot, you need to initialize it with your wallet keys.\n\n"
                f"<b>Required Steps:</b>\n"
                f"1. Add funds to your account (minimum amount required)\n"
                f"2. Initialize bot with your wallet keys\n\n"
                f"<b>⚠️ SECURITY WARNING:</b>\n"
                f"Your private key is sensitive data. Never share it with anyone!\n\n"
                f"Click the button below to initialize your bot:",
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

    keyboard = [
        [
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
            InlineKeyboardButton(
                "➕ Create Wallet", callback_data="start_create_wallet"
            ),
        ],
        [
            InlineKeyboardButton(
                "🗑️ Delete Wallet", callback_data="start_delete_wallet"
            ),
            InlineKeyboardButton(
                "👤 Account Settings", callback_data="start_manage_account"
            ),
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

        await query.message.reply_text(
            bot_info, reply_markup=reply_markup, parse_mode="HTML"
        )

    # Add navigation after listing bots
    if bot_list:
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
            "🤖 <b>Your Bots</b>", reply_markup=reply_markup, parse_mode="HTML"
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
    await query.message.reply_text(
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
            await query.message.reply_text(
                f"❌ <b>Wallet Limit Exceeded</b>\n\n"
                f"{user.first_name}, you've reached the maximum number of wallets allowed.\n\n"
                f"Please delete an existing wallet first using /delete_wallet.",
                parse_mode="HTML",
            )
        else:
            await query.message.reply_text(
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

<b>What's next?</b>
• Create a trading bot with this wallet
• View all your wallets
• Create another wallet"""

    # Add useful action buttons
    keyboard = [
        [
            InlineKeyboardButton("🤖 Create Bot", callback_data="start_create_bot"),
            InlineKeyboardButton("💼 My Wallets", callback_data="start_wallets"),
        ],
        [
            InlineKeyboardButton("➕ Create Another Wallet", callback_data="start_create_wallet"),
            InlineKeyboardButton("🏠 Main Menu", callback_data="start_over"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(success_text, reply_markup=reply_markup, parse_mode="HTML")
    logger.info(f"Created wallet {wallet_id} for user {user.id} ({user.username})")


async def create_bot_from_callback(query, context):
    """Create bot from callback"""
    user = query.from_user

    # Get user info
    user_response = api_client.get_user_by_telegram_id(user.id)
    if not user_response or user_response.get("error"):
        await query.message.reply_text(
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
        await query.message.reply_text(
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

        await query.message.reply_text(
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

    await query.message.reply_text(
        f"🤖 <b>Create New Bot</b>\n\n"
        f"Select a wallet to assign to your bot:\n\n"
        f"<b>Available wallets:</b> {len(available_wallets)}",
        reply_markup=reply_markup,
        parse_mode="HTML",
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
    if response and not response.get("error"):
        await query.message.reply_text("Bot activated successfully.")
    else:
        await query.message.reply_text("Failed to activate bot.")


async def deactivate_bot(query, context, bot_id):
    """Deactivate a bot"""
    response = api_client.update_bot_status(
        "", bot_id, False
    )  # user_id not needed for deactivation
    if response and not response.get("error"):
        await query.message.reply_text("Bot deactivated successfully.")
    else:
        await query.message.reply_text("Failed to deactivate bot.")


async def delete_bot(query, context, bot_id):
    """Delete a bot"""
    response = api_client.delete_bot(bot_id)
    if response and not response.get("error"):
        await query.message.reply_text("Bot deleted successfully.")
    else:
        await query.message.reply_text("Failed to delete bot.")


async def initialize_bot_from_bots_list(query, context, bot_id=None):
    """Initialize bot from bots list or creation flow"""
    user_id = query.from_user.id

    # Handle different initialization scenarios
    if bot_id:
        # Initialize existing bot - need to get wallet_id from bot data
        # First get the user's UUID from the API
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
    init_response = api_client.initialize_bot(
        str(bot_id) if bot_id else context.user_data.get("bot_id")
    )

    if init_response and not init_response.get("error"):
        success_message = "✅ <b>Bot Initialized Successfully!</b>\n\n"
        success_message += "Your bot is now active and ready to trade!\n\n"
        success_message += "<b>Next Steps:</b>\n"
        success_message += "• Monitor your bot's performance\n"
        success_message += "• Check the exchange for trading activity\n"
        success_message += "• Use /bots to manage your bots"

        await query.message.reply_text(success_message, parse_mode="HTML")

        # Clear temporary data
        context.user_data.pop("private_key", None)
        context.user_data.pop("public_key", None)
        context.user_data.pop("bot_id", None)

    else:
        error_detail = (
            init_response.get("detail", "Unknown error")
            if init_response
            else "No response"
        )
        await query.message.reply_text(
            f"❌ <b>Bot Initialization Failed</b>\n\n"
            f"Error: {error_detail}\n\n"
            f"Please try again or contact support.",
            parse_mode="HTML",
        )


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

<b>Main Commands:</b>
• /wallets - View all your wallets
• /create_wallet - Create a new wallet
• /bots - View all your bots
• /create_bot - Create a trading bot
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
