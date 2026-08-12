"""Telegram bot entry point (python-telegram-bot)."""
from telegram import Update
from telegram.ext import Application, ApplicationBuilder

from ..core.config import get_settings


def build_app() -> Application:
    settings = get_settings()
    application = ApplicationBuilder().token(settings.telegram_bot_token).build()
    from .handlers import register_handlers

    register_handlers(application)
    return application


def run_bot_blocking() -> None:
    """Start the bot using long-polling (no public URL / webhook needed)."""
    app = build_app()
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)