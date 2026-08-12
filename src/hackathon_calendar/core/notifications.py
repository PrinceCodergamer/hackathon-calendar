"""Thin async wrapper around python-telegram-bot's Bot for sending messages."""
from telegram import Bot, InlineKeyboardMarkup

from .config import get_settings


_bot: Bot | None = None


def get_bot() -> Bot:
    global _bot
    if _bot is None:
        token = get_settings().telegram_bot_token
        if not token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not set (see .env.example)")
        _bot = Bot(token=token)
    return _bot


def is_authorized(chat_id: int) -> bool:
    return chat_id in set(get_settings().allowed_chat_ids)


async def send_message(
    chat_id: int,
    text: str,
    keyboard: InlineKeyboardMarkup | None = None,
    parse_mode: str = "HTML",
) -> None:
    """Send a text message (HTML by default)."""
    kwargs = {"chat_id": chat_id, "text": text}
    if parse_mode:
        kwargs["parse_mode"] = parse_mode
    if keyboard is not None:
        kwargs["reply_markup"] = keyboard
    await get_bot().send_message(**kwargs)