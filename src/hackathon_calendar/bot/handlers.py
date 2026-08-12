"""Command and callback handlers for the Telegram bot."""
import asyncio
import html

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from ..core import formatting as fmt
from ..core.config import get_settings
from ..core.models import Hackathon, Subscription
from ..core.notifications import is_authorized, send_message
from ..core.db import session_scope

WELCOME = (
    "🏆 <b>Hackathon Calendar</b>\n\n"
    "I watch hackathons on Devpost, Devfolio, Unstop and Commudle, and remind you before deadlines.\n\n"
    "<b>Commands</b>\n"
    "🔎 /discover — latest discovered hackathons\n"
    "🔍 /search &lt;query&gt; — search by title\n"
    "📋 /mytracked — hackathons you're following\n"
    "🚨 /today — deadlines hitting today\n"
    "🔑 /sync — import which hackathons you've registered (needs a saved session)\n"
    "💡 /help — this message\n\n"
    "Tap <b>＋ Track</b> on a card to follow it, then <b>✅ I registered</b> once you sign up.\n"
    "To auto-import your registrations: run <code>capture_session.py --source unstop</code> locally, "
    "then /sync here."
)


def _settings():
    return get_settings()


def _tz_and_lookaheads():
    s = _settings()
    return s.timezone, tuple(s.reminder_lookahead_days)


def _require_auth(chat_id: int) -> bool:
    if is_authorized(chat_id):
        return True
    return False


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if not _require_auth(chat_id):
        await update.effective_message.reply_text("⛔ Not authorized.")
        return
    await update.effective_message.reply_text(WELCOME, parse_mode=ParseMode.HTML)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _require_auth(update.effective_chat.id):
        return
    await update.effective_message.reply_text(WELCOME, parse_mode=ParseMode.HTML)


async def cmd_discover(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if not _require_auth(chat_id):
        return
    tz, lookaheads = _tz_and_lookaheads()
    limit = 10
    with session_scope() as s:
        rows = (
            s.query(Hackathon)
            .order_by(Hackathon.registration_deadline.is_(None), Hackathon.registration_deadline)
            .limit(limit)
            .all()
        )
    if not rows:
        await send_message(chat_id, "No hackathons yet — run a scrape first (`scripts/run_scraper.py`).")
        return
    from .keyboards import track_keyboard

    for h in rows:
        msg = fmt.hackathon_card(h, tz, lookaheads)
        await send_message(chat_id, msg, keyboard=track_keyboard(h.id))
    if len(rows) == limit:
        await send_message(chat_id, "Showing first results. Use /search <key> to narrow down.")


async def cmd_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if not _require_auth(chat_id):
        return
    query_txt = " ".join(context.args or [])
    if not query_txt:
        await update.effective_message.reply_text("Usage: /search <keyword>")
        return
    tz, lookaheads = _tz_and_lookaheads()
    like = f"%{query_txt.lower()}%"
    with session_scope() as s:
        rows = (
            s.query(Hackathon)
            .filter(Hackathon.title.ilike(like))
            .order_by(Hackathon.registration_deadline.is_(None), Hackathon.registration_deadline)
            .limit(15)
            .all()
        )
    if not rows:
        await send_message(chat_id, f"Nothing found for “{html.escape(query_txt)}”.")
        return
    from .keyboards import track_keyboard

    for h in rows:
        await send_message(chat_id, fmt.hackathon_card(h, tz, lookaheads), keyboard=track_keyboard(h))


async def cmd_mytracked(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if not _require_auth(chat_id):
        return
    tz, lookaheads = _tz_and_lookaheads()
    with session_scope() as s:
        rows = (
            s.query(Hackathon)
            .join(Subscription, Subscription.hackathon_id == Hackathon.id)
            .filter(Subscription.chat_id == chat_id)
            .order_by(Hackathon.registration_deadline.is_(None), Hackathon.registration_deadline)
            .all()
        )
    if not rows:
        await send_message(chat_id, "You're not tracking anything yet. Use /discover then tap ＋ Track.")
        return
    from .keyboards import hackathon_actions_keyboard

    for h in rows:
        # fetch registration flag for this chat
        with session_scope() as s2:
            sub = (
                s2.query(Subscription)
                .filter_by(chat_id=chat_id, hackathon_id=h.id)
                .first()
            )
            is_reg = bool(sub and sub.is_registered)
        await send_message(
            chat_id,
            fmt.hackathon_card(h, tz, lookaheads),
            keyboard=hackathon_actions_keyboard(h.id, is_reg),
        )


async def cmd_today(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if not _require_auth(chat_id):
        return
    from ..core.util.time import now_utc

    tz, lookaheads = _tz_and_lookaheads()
    # deadlines within the next 24h
    now = now_utc()
    from datetime import timedelta

    horizon = now + timedelta(hours=24)
    with session_scope() as s:
        rows = (
            s.query(Hackathon)
            .filter(
                (Hackathon.registration_deadline >= now)
                & (Hackathon.registration_deadline <= horizon)
            )
            .order_by(Hackathon.registration_deadline)
            .all()
        )
    if not rows:
        await send_message(chat_id, "No deadlines in the next 24 hours. 🎉")
        return
    await send_message(chat_id, f"🚨 <b>Deadlines in the next 24h:</b>")
    for h in rows:
        await send_message(chat_id, fmt.hackathon_card(h, tz, lookaheads))


async def cmd_sync(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    if not _require_auth(chat_id):
        return
    from ..sources.registration import _REG_PAGE, session_exists

    sources = [s for s in _REG_PAGE if session_exists(s)]
    if not sources:
        await update.effective_message.reply_text(
            "No saved sessions found. On this machine run:\n"
            "<code>uv run python scripts/capture_session.py --source unstop</code>\n"
            "Log in yourself, then press Enter. Then /sync here.",
            parse_mode=ParseMode.HTML,
        )
        return

    await update.effective_message.reply_text(
        f"Importing registrations from: {', '.join(sources)} … "
        "(this opens a headless browser, takes a few seconds)"
    )

    from ..sources.registration import sync_registrations

    async def run() -> str:
        lines = []
        for s in sources:
            try:
                report = await asyncio.to_thread(sync_registrations, s, chat_id)
            except Exception as exc:  # noqa: BLE001 - report as line, keep going
                lines.append(f"<b>{s}</b>: error — {html.escape(repr(exc))}")
                continue
            m, u = len(report.matched), len(report.unmatched)
            lines.append(f"<b>{s}</b>: {m} matched, {u} unmatched")
            for hit in report.matched:
                lines.append(f"  • {html.escape(hit.title)} → registered")
            for hit in report.unmatched[:5]:
                lines.append(f"  • {html.escape(hit.title)} (not found in DB)")
            if len(report.unmatched) > 5:
                lines.append(f"  … and {len(report.unmatched) - 5} more unmatched")
            for e in report.errors:
                lines.append(f"  ⚠️ {html.escape(e)}")
        return "\n".join(lines)

    summary = await run()
    await update.effective_message.reply_text(summary, parse_mode=ParseMode.HTML)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    chat_id = query.message.chat.id if query.message else query.from_user.id
    await query.answer()
    if not is_authorized(chat_id):
        await query.answer("Not authorized", show_alert=True)
        return
    data = query.data or ""
    await query.answer()
    action, _, raw_id = data.partition(":")
    if not raw_id.isdigit():
        return
    hackathon_id = int(raw_id)

    tz, lookaheads = _tz_and_lookaheads()

    with session_scope() as s:
        h = s.query(Hackathon).get(hackathon_id)
        if h is None:
            await query.edit_message_text("That hackathon no longer exists.")
            return
        sub = s.query(Subscription).filter_by(chat_id=chat_id, hackathon_id=hackathon_id).first()
        if action == "track" and sub is None:
            s.add(Subscription(chat_id=chat_id, hackathon_id=hackathon_id, is_registered=False))
            reply = "✅ Tracking started."
        elif action == "reg":
            if sub is None:
                sub = Subscription(chat_id=chat_id, hackathon_id=hackathon_id, is_registered=True)
                s.add(sub)
            else:
                sub.is_registered = True
            reply = "📌 Noted — you're registered. I'll remind you about deadlines & updates."
        elif action == "untrack" and sub is not None:
            s.delete(sub)
            reply = "➖ Untracked."
        else:
            reply = None
        if reply is not None:
            await query.answer(reply)

        # Re-render the card with updated buttons.
        is_reg = bool(
            s.query(Subscription).filter_by(chat_id=chat_id, hackathon_id=h.id).first()
        )

    from .keyboards import hackathon_actions_keyboard

    try:
        await query.edit_message_text(
            fmt.hackathon_card(h, tz, _settings().reminder_lookahead_days),
            reply_markup=hackathon_actions_keyboard(h.id, is_reg),
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass  # message content unchanged — buttons just refresh


def register_handlers(app: Application) -> None:
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("discover", cmd_discover))
    app.add_handler(CommandHandler("search", cmd_search))
    app.add_handler(CommandHandler("mytracked", cmd_mytracked))
    app.add_handler(CommandHandler("today", cmd_today))
    app.add_handler(CommandHandler("sync", cmd_sync))
    app.add_handler(CallbackQueryHandler(handle_callback))