from aiogram import Router, types, Bot
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from database import get_requests_by_status, update_request_status
from keyboards import admin_panel_keyboard
import aiosqlite
from datetime import datetime, timedelta, timezone
import os
from google_calendar import add_to_google_calendar
from blocked_users import block_user, is_user_blocked, get_blocked_users

router = Router()

# Будем передавать ADMIN_IDS через dependency injection
DB_PATH = os.getenv("DB_PATH", "appointments.db")

async def delete_previous_message(chat_id: int, message_id: int, bot: Bot):
    """Удаление предыдущего сообщения бота"""
    try:
        await bot.delete_message(chat_id, message_id)
    except Exception as e:
        print(f"⚠️ Не удалось удалить сообщение: {e}")


# === Команда /admin ===
@router.message(Command("admin"))
async def admin_panel(message: types.Message, bot: Bot):
    if not message.from_user:
        return

    # Получаем ADMIN_IDS из bot.py
    from bot import ADMIN_IDS as admin_ids

    if message.from_user.id not in admin_ids:
        await message.answer("🚫 У вас нет доступа к админ-панели.")
        return

    # Удаляем сообщение с командой /admin
    try:
        await message.delete()
    except:
        pass

    sent_message = await message.answer("🛠 Админ-панель:", reply_markup=admin_panel_keyboard())

    # Сохраняем ID сообщения для админа
    from bot import user_last_messages
    user_last_messages[message.from_user.id] = sent_message.message_id


# === Принятые заказы ===
@router.callback_query(lambda c: c.data == "admin:accepted_orders")
async def show_accepted_orders(callback: CallbackQuery, bot: Bot):
    # Удаляем предыдущее сообщение
    from bot import user_last_messages
    last_message_id = user_last_messages.get(callback.from_user.id)
    if last_message_id:
        await delete_previous_message(callback.message.chat.id, last_message_id, bot)

    three_weeks_ago = (datetime.now(timezone.utc) - timedelta(weeks=3)).date()

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT id, user_id, service_name, date
            FROM requests
            WHERE status = 'accepted' AND date >= ?
            """,
            (three_weeks_ago.isoformat(),),
        )
        rows = await cursor.fetchall()

    if not rows:
        sent_message = await callback.message.answer("Нет принятых заказов за последние 3 недели.")
    else:
        text = "✅ Принятые заказы за последние 3 недели:\n"
        for row in rows:
            request_id, user_id, service_name, date = row
            formatted_date = datetime.fromisoformat(date).strftime("%d.%m.%Y")
            text += f"#{request_id} | Пользователь: {user_id} | Услуга: {service_name} | Дата: {formatted_date}\n"
        sent_message = await callback.message.answer(text)

    # Сохраняем ID нового сообщения
    user_last_messages[callback.from_user.id] = sent_message.message_id
    await callback.answer()


# === Непринятые заказы ===
@router.callback_query(lambda c: c.data == "admin:pending_orders")
async def show_pending_orders(callback: CallbackQuery, bot: Bot):
    # Удаляем предыдущее сообщение
    from bot import user_last_messages
    last_message_id = user_last_messages.get(callback.from_user.id)
    if last_message_id:
        await delete_previous_message(callback.message.chat.id, last_message_id, bot)

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, user_id, service_name, date FROM requests WHERE status = 'pending'"
        )
        rows = await cursor.fetchall()

    if not rows:
        sent_message = await callback.message.answer("Нет ожидающих заказов.")
    else:
        text = "⏳ Не принятые заказы:\n"
        for row in rows:
            request_id, user_id, service_name, date = row
            formatted_date = datetime.fromisoformat(date).strftime("%d.%m.%Y")
            text += f"#{request_id} | Пользователь: {user_id} | Услуга: {service_name} | Дата: {formatted_date}\n"
        sent_message = await callback.message.answer(text)

    # Сохраняем ID нового сообщения
    user_last_messages[callback.from_user.id] = sent_message.message_id
    await callback.answer()


# === Заблокированные пользователи ===
@router.callback_query(lambda c: c.data == "admin:blocked_users")
async def show_blocked_users(callback: CallbackQuery, bot: Bot):
    # Удаляем предыдущее сообщение
    from bot import user_last_messages
    last_message_id = user_last_messages.get(callback.from_user.id)
    if last_message_id:
        await delete_previous_message(callback.message.chat.id, last_message_id, bot)

    blocked_users = await get_blocked_users()

    if not blocked_users:
        sent_message = await callback.message.answer("🚫 Нет заблокированных пользователей.")
    else:
        text = "🚫 Заблокированные пользователи:\n"
        for user in blocked_users:
            user_id, username, full_name, blocked_at = user
            text += f"👤 {full_name} (@{username}) - ID: {user_id}\n"
            text += f"   Заблокирован: {datetime.fromisoformat(blocked_at).strftime('%d.%m.%Y %H:%M')}\n\n"

        sent_message = await callback.message.answer(text)

    # Сохраняем ID нового сообщения
    user_last_messages[callback.from_user.id] = sent_message.message_id
    await callback.answer()


# === Обработка действий админа ===
@router.callback_query(lambda c: c.data.startswith("admin:"))
async def admin_action(callback: CallbackQuery, bot: Bot):
    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer("Некорректные данные для обработки.", show_alert=True)
        return

    action, status, request_id = parts
    request_id = int(request_id)

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT user_id, username, full_name, service_name, date FROM requests WHERE id = ?",
            (request_id,),
        )
        row = await cursor.fetchone()
        if not row:
            await callback.answer("Заявка не найдена", show_alert=True)
            return
        user_id, username, full_name, service_name, date_iso = row

        if status == "accept":
            await db.execute(
                "UPDATE requests SET status = ? WHERE id = ?", ("accepted", request_id)
            )
            await bot.send_message(
                user_id,
                f"✅ Ваша запись #{request_id} на {service_name} ({datetime.fromisoformat(date_iso).strftime('%d.%m.%Y')}) подтверждена администратором.",
            )
            await callback.message.edit_text(
                callback.message.text + "\n\n✅ Заявка принята"
            )

            # Добавление записи в Google Календарь
            try:
                import asyncio
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, add_to_google_calendar_sync, service_name, date_iso, full_name, username)
                print(f"✅ Google Calendar: событие добавлено для заявки #{request_id}")
            except Exception as e:
                print(f"❌ Ошибка при добавлении в Google Calendar: {e}")

        elif status == "reject":
            await db.execute(
                "UPDATE requests SET status = ? WHERE id = ?", ("rejected", request_id)
            )
            await bot.send_message(
                user_id,
                f"❌ Ваша запись #{request_id} на {service_name} ({datetime.fromisoformat(date_iso).strftime('%d.%m.%Y')}) отклонена администратором.",
            )
            await callback.message.edit_text(
                callback.message.text + "\n\n❌ Заявка отклонена"
            )

        elif status == "block":
            # Блокируем пользователя в базе данных
            await block_user(user_id, username, full_name, callback.from_user.id)
            await bot.send_message(
                user_id,
                "🚫 Вы были заблокированы администратором и больше не можете отправлять заявки.",
            )
            await callback.message.edit_text(
                callback.message.text + "\n\n🚫 Пользователь заблокирован"
            )

        await db.commit()

    await callback.answer()


# Синхронная версия функции для Google Calendar
def add_to_google_calendar_sync(service_name, date_iso, user_full_name, username):
    """
    Синхронная версия функции для добавления в Google Calendar
    """
    try:
        from google_calendar import add_to_google_calendar_sync as google_sync
        return google_sync(service_name, date_iso, user_full_name, username)
    except Exception as e:
        print(f"❌ Ошибка в синхронной функции Google Calendar: {e}")
        return False


# === Регистрация роутера ===
def register_admin_handlers(dp, admin_ids=None):
    dp.include_router(router)