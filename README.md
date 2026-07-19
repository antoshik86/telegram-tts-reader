# Telegram TTS Reader

Читает непрочитанные сообщения Telegram голосом. Каждому пользователю можно назначить свой голос.

## Пошаговая инструкция

### Шаг 1: Установите Python

Скачайте Python 3.9+ с https://www.python.org/downloads/

При установке обязательно поставьте галочку **"Add Python to PATH"**.

### Шаг 2: Скачайте проект

```bash
git clone https://github.com/antoshik86/telegram-tts-reader.git
cd telegram-tts-reader
```

Или скачайте ZIP с GitHub и распакуйте.

### Шаг 3: Установите зависимости

```bash
pip install -r requirements.txt
```

### Шаг 4: Получите API ключи Telegram

1. Откройте https://my.telegram.org
2. Войдите в свой аккаунт Telegram (нужен номер телефона)
3. Нажмите **"API development tools"**
4. Заполните форму (название приложения можно любое)
5. Скопируйте **App api_id** и **App api_hash**

### Шаг 5: Настройте config.json

Откройте файл `config.json` и вставьте ваши ключи:

```json
{
  "api_id": 12345678,
  "api_hash": "ваш_ключ_здесь",
  "database_directory": "tdlib_data",
  "database_encryption_key": "любой_пароль",
  "voice_settings": {
    "default_voice": "ru-RU-DmitryNeural",
    "rate": "+0%",
    "volume": "+0%"
  },
  "user_voices": {},
  "chat_voices": {},
  "read_on_startup": true,
  "max_messages_per_chat": 50,
  "ignore_outgoing": true
}
```

Замените:
- `api_id` - ваш числовой ID
- `api_hash` - ваш строковый ключ
- `database_encryption_key` - любой пароль для шифрования базы

### Шаг 6: Настройте голоса (опционально)

Посмотрите список доступных голосов:

```bash
python list_voices.py
```

Выберите 1 и нажмите Enter чтобы увидеть русские голоса.

Назначьте голоса конкретным пользователям в `config.json`:

```json
"user_voices": {
  "12345678": "ru-RU-SvetlanaNeural",
  "87654321": "ru-RU-DmitryNeural"
}
```

Где ключ - это ID пользователя (узнать можно, например, через @userinfobot в Telegram).

### Шаг 7: Запустите

```bash
python main.py
```

При первом запуске:
1. Введите номер телефона
2. Введите код подтверждения
3. Если включена 2FA - введите пароль

После авторизации приложение начнёт читать непрочитанные сообщения.

## Доступные голоса

| Имя | Пол |
|-----|-----|
| ru-RU-DmitryNeural | Мужской |
| ru-RU-SvetlanaNeural | Женский |

## Управление

- **Ctrl+C** - остановить чтение
- Приложение читает сообщения автоматически
- Новые сообщения читаются сразу после получения

## Решение проблем

**Ошибка "Module not found":**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Ошибка подключения к Telegram:**
- Проверьте интернет
- Убедитесь, что API ключи правильные
- Попробуйте удалить папку `tdlib_data` и запустить заново

**Нет звука:**
- Проверьте, что включены колонки/наушники
- Убедитесь, что громкость не на минимуме
