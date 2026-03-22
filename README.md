# Telegram автоответчик (через ваш аккаунт)

Этот скрипт отвечает **только на входящие сообщения** (по умолчанию — только в личке), от имени **вашего** Telegram‑аккаунта.

## Быстрый старт (Windows / PowerShell)

1) Получите `api_id` и `api_hash` на `my.telegram.org` → **API development tools**.

2) Установите зависимости:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Если PowerShell ругается на `Activate.ps1` (ExecutionPolicy), можно без активации:
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python .\tg_autoreply.py
```

3) Создайте `.env` и заполните:
```powershell
Copy-Item .env.example .env
notepad .env
```

4) Запустите:
```powershell
python .\tg_autoreply.py
```

При первом запуске Telethon попросит код подтверждения (и пароль 2FA, если включён) — после этого создастся файл сессии `tg_autoreply.session`.

## Настройки
- `AUTO_REPLY_TEXT` — текст ответа.
- `AUTO_REPLY_COOLDOWN_SECONDS` — задержка (в секундах) между автоответами в одном чате.
- `AUTO_REPLY_PRIVATE_ONLY=true` — отвечать только в личных чатах (рекомендуется).
- `ALLOWLIST_USERNAMES` / `BLOCKLIST_USERNAMES` — список usernames через запятую (без `@`).

## Важно
- Не используйте это для спама — можно получить ограничения/бан.
- Никому не отправляйте `.env` и `tg_autoreply.session`.
