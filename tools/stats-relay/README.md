# Ретранслятор анонімних результатів OptimaX → Telegram

OptimaX (лише за згодою користувача) надсилає результати тестів сюди, а не напряму в Telegram: токен бота в
програмі витягнув би з exe будь-хто й міг би керувати ботом. Ретранслятор тримає токен у секретах, перевіряє
формат кожного запису, обмежує частоту (20 записів на годину з однієї адреси) і пересилає коротке повідомлення.

## Розгортання (Cloudflare Workers, безкоштовно)

1. Бот: у Telegram напишіть @BotFather → `/newbot` → збережіть **токен**. Напишіть своєму боту будь-що.
2. chat_id: відкрийте `https://api.telegram.org/bot<ТОКЕН>/getUpdates` — число в `"chat":{"id": …}`.
3. У цій папці: `npx wrangler login`, потім `npx wrangler secret put BOT_TOKEN` і `npx wrangler secret put CHAT_ID`.
4. `npx wrangler deploy` — він покаже адресу на кшталт `https://optimax-stats.<ім'я>.workers.dev`.
5. Адресу з `/v1/result` у кінці вписати в `RELAY_URL` у `src/core/telemetry.py` (зараз — Worker автора). Порожньо — функції в
   програмі немає зовсім (навіть питання).

Перевірка: `curl -X POST https://…/v1/result -H "Content-Type: application/json" -d @sample.json` → у Telegram
приходить повідомлення.
