"""Account-related callback handlers."""

import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from services.api_client import api_client

logger = logging.getLogger(__name__)


async def show_account_management_impl(user, message, is_from_command=False):
    """Shared implementation for showing account management/profile.
    
    Args:
        user: The telegram user object
        message: The message object to reply to
        is_from_command: If True, shows command-style keyboard, otherwise callback-style
    """
    user_data = api_client.get_user(user.id)

    if not user_data or user_data.get("error"):
        await message.reply_text(
            f"❌ {user.first_name}, failed to retrieve your profile information.",
            parse_mode="HTML",
        )
        return

    user_uuid = user_data.get("user_id")
    telegram_username = user_data.get("telegram_username", "N/A")
    created_at = user_data.get("created_at", "Unknown")

    # Format date
    try:
        from datetime import datetime
        if isinstance(created_at, str):
            dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            created_at_formatted = dt.strftime("%b %d, %Y")
        else:
            created_at_formatted = str(created_at)
    except:
        created_at_formatted = str(created_at)

    # Get wallet and bot counts
    wallets_response = api_client.get_user_wallets(str(user_uuid))
    wallet_count = 0
    if wallets_response:
        wallets = (
            wallets_response.get("wallets", [])
            if isinstance(wallets_response, dict)
            else wallets_response
        )
        wallet_count = len(wallets) if wallets else 0

    bots_response = api_client.get_user_bots(str(user_uuid))
    bot_count = 0
    if bots_response and isinstance(bots_response, list):
        bot_count = len(bots_response)

    profile_text = f"""👤 <b>Your Account</b>

<b>Profile Information:</b>
👤 Name: {user.first_name}
🆔 Username: @{telegram_username}
📅 Member since: {created_at_formatted}

<b>Your Assets:</b>
💼 Wallets: {wallet_count}/2
🤖 Bots: {bot_count}/2

ℹ️ <i>You can have up to 2 wallets and 2 bots per account</i>
"""

    if is_from_command:
        # Command style keyboard
        keyboard = [
            [
                InlineKeyboardButton(
                    "💼 My Wallets", callback_data="start_wallets"
                ),
                InlineKeyboardButton(
                    "🤖 My Bots", callback_data="start_bots"
                ),
            ],
            [
                InlineKeyboardButton(
                    "🏠 Main Menu",
                    callback_data="start_over",
                ),
            ],
        ]
    else:
        # Callback style keyboard with "Delete Account" button
        keyboard = [
            [
                InlineKeyboardButton(
                    "🏠 Main Menu",
                    callback_data="start_over",
                ),
            ],
            [
                InlineKeyboardButton(
                    "💼 My Wallets", callback_data="start_wallets"
                ),
                InlineKeyboardButton(
                    "🤖 My Bots", callback_data="start_bots"
                ),
            ],
            [
                InlineKeyboardButton(
                    "🗑️ Delete Account",
                    callback_data="start_delete_account",
                ),
            ],
        ]

    reply_markup = InlineKeyboardMarkup(keyboard)
    await message.reply_text(
        profile_text, reply_markup=reply_markup, parse_mode="HTML"
    )


async def show_account_management(query, context):
    """Show account management - callback wrapper"""
    user = query.from_user
    await show_account_management_impl(user, query.message, is_from_command=False)


async def show_delete_account_confirmation(query, context):
    """Show confirmation for account deletion"""
    user = query.from_user

    keyboard = [
        [
            InlineKeyboardButton(
                "✅ Yes, Delete My Account",
                callback_data="confirm_delete_account",
            ),
        ],
        [
            InlineKeyboardButton(
                "❌ Cancel",
                callback_data="start_manage_account",
            ),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.message.reply_text(
        f"⚠️ <b>Delete Account</b>\n\n"
        f"{user.first_name}, are you sure you want to delete your account?\n\n"
        f"<b>This action will:</b>\n"
        f"• Delete all your wallets\n"
        f"• Delete all your bots\n"
        f"• Remove all your data\n\n"
        f"<b>⚠️ This action CANNOT be undone!</b>",
        reply_markup=reply_markup,
        parse_mode="HTML",
    )


async def confirm_delete_account(query, context):
    """Confirm and execute account deletion"""
    user = query.from_user

    try:
        # Get user info
        user_data = api_client.get_user(user.id)
        if not user_data or user_data.get("error"):
            await query.message.reply_text(
                "❌ Unable to retrieve user information.",
                parse_mode="HTML",
            )
            return

        user_uuid = str(user_data.get("user_id"))

        # Delete the account
        result = api_client.delete_user(user_uuid)

        if result and not result.get("error"):
            await query.message.reply_text(
                f"✅ <b>Account Deleted</b>\n\n"
                f"{user.first_name}, your account has been successfully deleted.\n\n"
                f"All your wallets, bots, and data have been removed.\n\n"
                f"If you change your mind, you can always create a new account by using /start.",
                parse_mode="HTML",
            )
        else:
            error_msg = result.get("detail", "Unknown error") if isinstance(result, dict) else "Unknown error"
            await query.message.reply_text(
                f"❌ Failed to delete account.\n\n"
                f"Error: {error_msg}\n\n"
                f"Please try again or contact support.",
                parse_mode="HTML",
            )
    except Exception as e:
        logger.error(f"Error deleting account: {e}", exc_info=True)
        await query.message.reply_text(
            "❌ An error occurred. Please try again later.",
            parse_mode="HTML",
        )

