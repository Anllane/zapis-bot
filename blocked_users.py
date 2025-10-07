import aiosqlite
import os

DB_PATH = os.getenv("DB_PATH", "appointments.db")

async def init_blocked_users_table():
    """
    Инициализация таблицы заблокированных пользователей.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS blocked_users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                blocked_at TEXT,
                blocked_by INTEGER
            )
            """
        )
        await db.commit()

async def block_user(user_id, username, full_name, blocked_by_admin_id):
    """
    Блокировка пользователя.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT OR REPLACE INTO blocked_users
            (user_id, username, full_name, blocked_at, blocked_by)
            VALUES (?, ?, ?, datetime('now'), ?)
            """,
            (user_id, username, full_name, blocked_by_admin_id)
        )
        await db.commit()

async def unblock_user(user_id):
    """
    Разблокировка пользователя.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM blocked_users WHERE user_id = ?",
            (user_id,)
        )
        await db.commit()

async def is_user_blocked(user_id):
    """
    Проверка, заблокирован ли пользователь.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT user_id FROM blocked_users WHERE user_id = ?",
            (user_id,)
        )
        row = await cursor.fetchone()
        return row is not None

async def get_blocked_users():
    """
    Получение списка всех заблокированных пользователей.
    """
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT user_id, username, full_name, blocked_at FROM blocked_users"
        )
        return await cursor.fetchall()