#!/bin/bash

echo "📦 Установка бота как systemd службы..."

# Создание файла службы
sudo cat > /etc/systemd/system/zapis-bot.service << EOF
[Unit]
Description=Telegram Zapis Bot
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
ExecStart=$(pwd)/start_bot.sh
Restart=always
RestartSec=10
StandardOutput=file:$(pwd)/logs/bot.log
StandardError=file:$(pwd)/logs/bot-error.log

[Install]
WantedBy=multi-user.target
EOF

# Перезагрузка systemd
sudo systemctl daemon-reload

# Включение автозапуска
sudo systemctl enable zapis-bot.service

echo "✅ Служба установлена!"
echo "🔧 Команды управления:"
echo "   sudo systemctl start zapis-bot    # Запустить"
echo "   sudo systemctl stop zapis-bot     # Остановить"
echo "   sudo systemctl status zapis-bot   # Статус"
echo "   sudo journalctl -u zapis-bot -f   # Логи"