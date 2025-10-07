import asyncio
import logging
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from database import init_db
from blocked_users import init_blocked_users_table
from admin_handlers import register_admin_handlers
from user_handlers import register_user_handlers
from notifications import notify_admins_about_today

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Конфигурация
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS_STR = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(admin_id) for admin_id in ADMIN_IDS_STR.split(",") if admin_id.strip()]

# Хранилище для ID последних сообщений пользователей
user_last_messages = {}

# Отладочная информация
print(f"🔧 Загружены переменные:")
print(f"   BOT_TOKEN: {'✅' if BOT_TOKEN else '❌'}")
print(f"   ADMIN_IDS: {ADMIN_IDS} (из строки '{ADMIN_IDS_STR}')")

# Проверка наличия токена
if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN не найден в .env")

# Создание экземпляров бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def main():
    """Главная функция запуска бота"""

    # Инициализация базы данных
    await init_db()
    await init_blocked_users_table()  # Инициализация таблицы заблокированных пользователей

    # Регистрация обработчиков
    register_user_handlers(dp)
    register_admin_handlers(dp, ADMIN_IDS)

    # Запуск уведомлений администраторам
    asyncio.create_task(notify_admins_about_today(bot, ADMIN_IDS))

    logging.info("✅ Бот запущен и готов к работе!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("🛑 Бот остановлен.")