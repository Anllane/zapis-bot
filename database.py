import aiosqlite

DB_PATH = "appointments.db"


async def init_db():
    """
    Инициализация базы данных.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                full_name TEXT,
                service_name TEXT,
                date TEXT,
                status TEXT,
                created_at TEXT
            )
            """
        )
        await db.commit()


async def add_request(user_id, username, full_name, service_name, date, status="pending"):
    """
    Добавление новой заявки.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO requests (user_id, username, full_name, service_name, date, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (user_id, username, full_name, service_name, date, status),
        )
        await db.commit()


async def get_last_request_id(user_id, service_name, date):
    """
    Получение ID последней добавленной заявки пользователя.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT id FROM requests
            WHERE user_id = ? AND service_name = ? AND date = ?
            ORDER BY id DESC LIMIT 1
            """,
            (user_id, service_name, date)
        )
        row = await cursor.fetchone()
        return row[0] if row else None


async def get_requests_by_status(status):
    """
    Получение всех заявок с указанным статусом.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM requests WHERE status = ? ORDER BY date DESC", (status,)
        )
        return await cursor.fetchall()


async def update_request_status(request_id, new_status):
    """
    Обновление статуса заявки.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE requests SET status = ? WHERE id = ?", (new_status, request_id)
        )
        await db.commit()