import os
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Получаем пути из переменных окружения
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE")
GOOGLE_CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID")

def add_to_google_calendar_sync(service_name, date_iso, user_full_name, username):
    """
    Синхронное добавление события в Google Календарь.
    """
    try:
        print(f"🔧 Попытка добавить в Google Calendar: {service_name} для {user_full_name}")
        print(f"📁 Ищем файл credentials по пути: {GOOGLE_CREDENTIALS_FILE}")
        print(f"📁 Текущая рабочая директория: {os.getcwd()}")

        # Проверяем существование файла credentials
        if not os.path.exists(GOOGLE_CREDENTIALS_FILE):
            print(f"❌ Файл credentials не найден: {GOOGLE_CREDENTIALS_FILE}")
            print("📂 Содержимое текущей директории:")
            for file in os.listdir('.'):
                print(f"   - {file}")
            return False

        print(f"✅ Файл credentials найден: {GOOGLE_CREDENTIALS_FILE}")

        # Загружаем credentials
        credentials = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE)
        service = build("calendar", "v3", credentials=credentials)

        # Создаем временные метки
        event_date = datetime.fromisoformat(date_iso).date()
        event_start = datetime.combine(event_date, datetime.strptime("10:00", "%H:%M").time())
        event_end = datetime.combine(event_date, datetime.strptime("11:00", "%H:%M").time())

        # Формируем событие
        event = {
            "summary": f"{service_name} для {user_full_name} (@{username})",
            "description": "Запись через Telegram-бот",
            "start": {
                "dateTime": event_start.isoformat(),
                "timeZone": "Europe/Moscow"
            },
            "end": {
                "dateTime": event_end.isoformat(),
                "timeZone": "Europe/Moscow"
            },
        }

        print(f"📅 Создаем событие: {event['summary']}")

        # Добавляем событие в календарь
        event_result = service.events().insert(
            calendarId=GOOGLE_CALENDAR_ID,
            body=event
        ).execute()

        print(f"✅ Успешно добавлено в Google Calendar: {service_name} — {user_full_name}")
        print(f"🔗 Ссылка на событие: {event_result.get('htmlLink')}")
        return True

    except Exception as e:
        print(f"❌ Ошибка при добавлении события в Google Календарь: {e}")
        return False


# Асинхронная обертка для обратной совместимости
async def add_to_google_calendar(service_name, date_iso, user_full_name, username):
    """
    Асинхронная обертка для синхронной функции.
    """
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None,
        add_to_google_calendar_sync,
        service_name, date_iso, user_full_name, username
    )