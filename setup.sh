#!/bin/bash

echo "🚀 Настройка Telegram бота..."

# Обновление системы
sudo apt update && sudo apt upgrade -y

# Установка Python и pip
sudo apt install -y python3 python3-pip python3-venv

# Создание виртуального окружения
python3 -m venv .venv
source .venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt

# Создание директории для логов
mkdir -p logs

echo "✅ Настройка завершена!"
echo "📝 Не забудьте:"
echo "   1. Создать файл .env с переменными окружения"
echo "   2. Добавить файл service_account.json"
echo "   3. Запустить бота: python bot.py"