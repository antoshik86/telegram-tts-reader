# Telegram TTS Reader

Приложение для чтения непрочитанных сообщений Telegram голосом с разными голосами для разных пользователей.

## Установка

1. Установите Python 3.9+

2. Установите зависимости:
```bash
pip install -r requirements.txt
```

3. Получите API ID и API Hash:
   - Перейдите на https://my.telegram.org
   - Войдите в аккаунт
   - Создайте приложение
   - Скопируйте API ID и API Hash

4. Настройте config.json:
```json
{
  "api_id": "ваш_api_id",
  "api_hash": "ваш_api_hash",
  "user_voices": {
    "12345678": "ru-RU-SvetlanaNeural",
    "87654321": "ru-RU-DmitryNeural"
  }
}
```

## Использование

### Список доступных голосов

```bash
python list_voices.py
```

### Запуск чтения

```bash
python main.py
```

## Настройка голосов

### Русские голоса (edge-tts)

| Имя | Пол | Описание |
|-----|-----|----------|
| ru-RU-DmitryNeural | Мужской | Натуральный мужской голос |
| ru-RU-SvetlanaNeural | Женский | Натуральный женский голос |

### Маппинг пользователей

В `config.json` секция `user_voices`:

```json
"user_voices": {
  "12345678": "ru-RU-SvetlanaNeural",
  "87654321": "ru-RU-DmitryNeural"
}
```

Где ключ - это ID пользователя в Telegram.

### Маппинг чатов

В `config.json` секция `chat_voices`:

```json
"chat_voices": {
  "-1001234567890": "ru-RU-DmitryNeural"
}
```

## Управление

- Приложение автоматически читает непрочитанные сообщения при запуске
- Новые сообщения читаются автоматически
- Нажмите Ctrl+C для остановки

## Требования

- Python 3.9+
- Windows 10/11
- Подключение к интернету
- Аккаунт Telegram с API доступом

## Примечания

- Голоса загружаются из Microsoft Edge TTS (требуется интернет)
- Для офлайн-работы можно заменить на pyttsx3
- При первом запуске потребуется авторизация в Telegram
