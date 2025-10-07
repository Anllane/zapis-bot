from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu_keyboard():
    """
    Клавиатура для выбора услуги.
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Комплексное обслуживание ПК (500р)",
                    callback_data="service:complex_pc",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Подбор и установка комплектующих (650р)",
                    callback_data="service:components",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Установка операционной системы (1000р)",
                    callback_data="service:os_install",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Установка специального ПО (350р)",
                    callback_data="service:software_install",
                )
            ],
        ]
    )

def admin_panel_keyboard():
    """
    Клавиатура для админ-панели.
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Принятые заказы",
                    callback_data="admin:accepted_orders"
                ),
                InlineKeyboardButton(
                    text="Не принятые заказы",
                    callback_data="admin:pending_orders"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Заблокированные пользователи",
                    callback_data="admin:blocked_users"
                )
            ]
        ]
    )