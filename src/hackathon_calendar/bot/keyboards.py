"""Inline keyboards for the bot."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def track_keyboard(hackathon_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("＋ Track", callback_data=f"track:{hackathon_id}")]]
    )


def hackathon_actions_keyboard(hackathon_id: int, is_registered: bool) -> InlineKeyboardMarkup:
    buttons = []
    if not is_registered:
        buttons.append(InlineKeyboardButton("✅ I registered", callback_data=f"reg:{hackathon_id}"))
    buttons.append(InlineKeyboardButton("➖ Untrack", callback_data=f"untrack:{hackathon_id}"))
    return InlineKeyboardMarkup([buttons])