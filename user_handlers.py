from aiogram import Router, types, Bot
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from keyboards import main_menu_keyboard
import os
from datetime import datetime, timedelta
import aiosqlite
from blocked_users import is_user_blocked

router = Router()

# Будем передавать ADMIN_IDS через dependency injection
DB_PATH = os.getenv("DB_PATH", "appointments.db")

# === Список услуг ===
SERVICE_NAMES = {
    "complex_pc": "Комплексное обслуживание ПК",
    "components": "Подбор и установка комплектующих",
    "os_install": "Установка операционной системы",
    "software_install": "Установка специального ПО",
}

async def delete_previous_message(chat_id: int, message_id: int, bot: Bot):
    """Удаление предыдущего сообщения бота"""
    try:
        await bot.delete_message(chat_id, message_id)
    except Exception as e:
        print(f"⚠️ Не удалось удалить сообщение: {e}")


# === Команда /start ===
@router.message(Command("start"))
async def start_handler(message: types.Message):
    # Проверяем, заблокирован ли пользователь
    if await is_user_blocked(message.from_user.id):
        await message.answer("🚫 Вы заблокированы и не можете использовать бота.")
        return

    # Удаляем сообщение с командой /start
    try:
        await message.delete()
    except:
        pass

    sent_message = await message.answer(
        "👋 Добро пожаловать! Выберите услугу, чтобы записаться:",
        reply_markup=main_menu_keyboard()
    )

    # Сохраняем ID сообщения для последующего удаления
    from bot import user_last_messages
    user_last_messages[message.from_user.id] = sent_message.message_id


# === Пользователь выбрал услугу ===
@router.callback_query(lambda c: c.data.startswith("service:"))
async def handle_service_selection(callback: CallbackQuery, bot: Bot):
    # Проверяем, заблокирован ли пользователь
    if await is_user_blocked(callback.from_user.id):
        await callback.message.answer("🚫 Вы заблокированы и не можете использовать бота.")
        await callback.answer()
        return

    # Удаляем предыдущее сообщение
    from bot import user_last_messages
    last_message_id = user_last_messages.get(callback.from_user.id)
    if last_message_id:
        await delete_previous_message(callback.message.chat.id, last_message_id, bot)

    _, service_key = callback.data.split(":")
    service_name = SERVICE_NAMES.get(service_key, "Неизвестная услуга")

    # Создаем клавиатуру с датами на 14 дней вперед
    today = datetime.now().date()
    buttons = []
    row = []

    for i in range(14):
        date = today + timedelta(days=i)
        date_iso = date.isoformat()
        date_formatted = date.strftime("%d.%m")

        row.append(
            InlineKeyboardButton(
                text=date_formatted,
                callback_data=f"date:{service_key}:{date_iso}"
            )
        )

        if len(row) == 3:  # 3 кнопки в строке
            buttons.append(row)
            row = []

    if row:  # Добавляем оставшиеся кнопки
        buttons.append(row)

    kb = InlineKeyboardMarkup(inline_keyboard=buttons)

    sent_message = await callback.message.answer(
        f"📅 Вы выбрали услугу: <b>{service_name}</b>\n"
        "Теперь выберите дату:",
        parse_mode="HTML",
        reply_markup=kb,
    )

    # Сохраняем ID нового сообщения
    user_last_messages[callback.from_user.id] = sent_message.message_id
    await callback.answer()


# === Выбор даты ===
@router.callback_query(lambda c: c.data.startswith("date:"))
async def handle_date_selection(callback: CallbackQuery, bot: Bot):
    # Проверяем, заблокирован ли пользователь
    if await is_user_blocked(callback.from_user.id):
        await callback.message.answer("🚫 Вы заблокированы и не можете использовать бота.")
        await callback.answer()
        return

    # Удаляем предыдущее сообщение
    from bot import user_last_messages
    last_message_id = user_last_messages.get(callback.from_user.id)
    if last_message_id:
        await delete_previous_message(callback.message.chat.id, last_message_id, bot)

    _, service_key, date_iso = callback.data.split(":")
    service_name = SERVICE_NAMES.get(service_key, "Неизвестная услуга")
    date_formatted = datetime.fromisoformat(date_iso).strftime("%d.%m.%Y")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Подтвердить запись",
                    callback_data=f"confirm:{service_key}:{date_iso}",
                ),
                InlineKeyboardButton(text="❌ Отмена", callback_data="cancel"),
            ]
        ]
    )

    sent_message = await callback.message.answer(
        f"📋 Подтвердите запись:\n\n"
        f"Услуга: <b>{service_name}</b>\n"
        f"Дата: <b>{date_formatted}</b>",
        parse_mode="HTML",
        reply_markup=kb,
    )

    # Сохраняем ID нового сообщения
    user_last_messages[callback.from_user.id] = sent_message.message_id
    await callback.answer()


async def notify_admins_about_new_request(bot: Bot, admin_ids: list, request_id: int, user_data: dict, service_name: str, date_iso: str):
    """Уведомление администраторов о новой заявке"""
    print(f"🔔 Начинаем уведомление админов о заявке #{request_id}")
    print(f"📋 ADMIN_IDS для уведомления: {admin_ids}")

    formatted_date = datetime.fromisoformat(date_iso).strftime("%d.%m.%Y")

    text = (
        f"📢 Новая заявка #{request_id}\n"
        f"Пользователь: @{user_data['username'] or user_data['user_id']}\n"
        f"Услуга: {service_name}\n"
        f"Дата: {formatted_date}\n"
        f"Статус: Ожидает"
    )

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Принять",
                    callback_data=f"admin:accept:{request_id}"
                ),
                InlineKeyboardButton(
                    text="Отклонить",
                    callback_data=f"admin:reject:{request_id}"
                ),
                InlineKeyboardButton(
                    text="Заблокировать",
                    callback_data=f"admin:block:{request_id}"
                ),
            ]
        ]
    )

    sent_count = 0
    for admin_id in admin_ids:
        try:
            print(f"📤 Отправляем уведомление админу {admin_id}...")
            await bot.send_message(admin_id, text, reply_markup=kb)
            sent_count += 1
            print(f"✅ Уведомление отправлено админу {admin_id}")
        except Exception as e:
            print(f"❌ Ошибка при отправке уведомления админу {admin_id}: {e}")

    print(f"📊 Итого отправлено уведомлений: {sent_count}/{len(admin_ids)}")


# === Подтверждение записи ===
@router.callback_query(lambda c: c.data.startswith("confirm:"))
async def confirm_booking(callback: CallbackQuery, bot: Bot):
    # Проверяем, заблокирован ли пользователь
    if await is_user_blocked(callback.from_user.id):
        await callback.message.answer("🚫 Вы заблокированы и не можете отправлять заявки.")
        await callback.answer()
        return

    # Удаляем предыдущее сообщение
    from bot import user_last_messages
    last_message_id = user_last_messages.get(callback.from_user.id)
    if last_message_id:
        await delete_previous_message(callback.message.chat.id, last_message_id, bot)

    print("🟡 Начало обработки подтверждения заявки")

    try:
        _, service_key, date_iso = callback.data.split(":")
        service_name = SERVICE_NAMES.get(service_key, "Неизвестная услуга")
        user = callback.from_user

        print(f"📝 Данные пользователя: ID={user.id}, Username=@{user.username}")

        # Добавляем заявку в базу данных
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO requests (user_id, username, full_name, service_name, date, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    user.id,
                    user.username,
                    user.full_name,
                    service_name,
                    date_iso,
                    "pending",
                    datetime.now().isoformat(),
                ),
            )
            await db.commit()
            cursor = await db.execute("SELECT last_insert_rowid()")
            row = await cursor.fetchone()
            request_id = row[0]
            print(f"✅ Заявка #{request_id} добавлена в БД")

        # Получаем ADMIN_IDS из bot.py через dependency injection
        from bot import ADMIN_IDS as admin_ids
        print(f"🔧 Получены ADMIN_IDS: {admin_ids}")

        # Уведомляем администраторов
        user_data = {
            'user_id': user.id,
            'username': user.username or 'нет_username',
            'full_name': user.full_name
        }
        print(f"🔔 Вызываем уведомление админов для заявки #{request_id}")
        await notify_admins_about_new_request(bot, admin_ids, request_id, user_data, service_name, date_iso)

        # Отправляем подтверждение пользователю
        date_formatted = datetime.fromisoformat(date_iso).strftime("%d.%m.%Y")
        sent_message = await callback.message.answer(
            f"✅ Заявка отправлена администратору, ожидайте ответа.\n\n"
            f"Номер заявки: #{request_id}\n"
            f"Услуга: <b>{service_name}</b>\n"
            f"Дата: <b>{date_formatted}</b>",
            parse_mode="HTML"
        )

        # Сохраняем ID нового сообщения
        user_last_messages[callback.from_user.id] = sent_message.message_id
        print("✅ Пользователь уведомлен о создании заявки")

    except Exception as e:
        print(f"❌ Критическая ошибка в confirm_booking: {e}")
        await callback.message.answer("❌ Произошла ошибка при создании заявки.")

    await callback.answer()


# === Обработка отмены ===
@router.callback_query(lambda c: c.data == "cancel")
async def handle_cancel(callback: CallbackQuery, bot: Bot):
    # Удаляем предыдущее сообщение
    from bot import user_last_messages
    last_message_id = user_last_messages.get(callback.from_user.id)
    if last_message_id:
        await delete_previous_message(callback.message.chat.id, last_message_id, bot)

    sent_message = await callback.message.answer("❌ Запись отменена.")

    # Сохраняем ID нового сообщения
    user_last_messages[callback.from_user.id] = sent_message.message_id
    await callback.answer()


# === Регистрация роутера ===
def register_user_handlers(dp):
    dp.include_router(router)