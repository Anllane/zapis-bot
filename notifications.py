from database import DB_PATH
import aiosqlite
from datetime import datetime
import asyncio

async def notify_admins_about_today(bot, ADMIN_IDS):
    """
    Оповещение администраторов о запланированных услугах на сегодня.
    """
    while True:
        today = datetime.now().date()

        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute(
                """
                SELECT id, user_id, username, full_name, service_name, date
                FROM requests
                WHERE date = ? AND status = 'accepted'
                """,
                (today.isoformat(),),
            )
            rows = await cursor.fetchall()

        if rows:
            text = "📅 Запланированные услуги на сегодня:\n"
            for row in rows:
                request_id, user_id, username, full_name, service_name, date = row
                formatted_date = datetime.fromisoformat(date).strftime("%d.%m.%Y")
                text += (
                    f"#{request_id} | Пользователь: @{username or user_id} | "
                    f"Услуга: {service_name} | Дата: {formatted_date}\n"
                )

            for admin_id in ADMIN_IDS:
                try:
                    await bot.send_message(admin_id, text)
                except Exception as e:
                    print(f"Ошибка при отправке уведомления администратору {admin_id}: {e}")
        else:
            print("На сегодня нет запланированных услуг.")

        await asyncio.sleep(24 * 60 * 60)