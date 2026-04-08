# Telegram Bio Parser

Скрипт для парсинга информации о пользователях Telegram по списку их ID с фильтрацией по ключевым словам в поле "О себе" (bio).

## Установка

1. Клонируйте репозиторий:
```bash
git clone https://github.com/rasnzz/tg_bio_parser.git
cd telegram_bio_parser
```

2. Установите зависимости:
```bash
pip install -r requirements.txt
```

3. Получите API ID и API Hash:
   - Заполните `.env` файл данными из `.env.example`

4. Скопируйте `.env.example` в `.env` и укажите свои данные:
```bash
cp .env.example .env
```
Отредактируйте `.env` файл, указав:
- `API_ID` - ваш API ID
- `API_HASH` - ваш API Hash
- `PHONE_NUMBER` - ваш номер телефона (в международном формате, например `+1234567890`)

## Использование

1. Подготовьте файл `user_ids.txt`, в котором каждая строка содержит один ID пользователя Telegram (например, `123456789`).

2. Запустите скрипт:
```bash
python main.py
```

3. При первом запуске вас попросят ввести номер телефона и код подтверждения, который придет в Telegram.

4. Результаты будут сохранены в файлы:
   - `filtered_users.csv` - таблица с результатами
   - `filtered_users.json` - результаты в формате JSON
   - `parser.log` - лог выполнения операций

## Формат вывода

Файл `filtered_users.csv` будет содержать следующие колонки:
- `user_id` - ID пользователя
- `username` - имя пользователя (если есть)
- `first_name` - имя
- `last_name` - фамилия
- `bio` - текст из поля "О себе"
- `found_keywords` - найденные ключевые слова, разделенные запятой

## Ключевые слова для фильтрации

Скрипт ищет следующие ключевые слова и ссылки в поле "О себе":
- twitter
- x.com
- linktr.ee
- linktree
- instagram
- youtube
- tiktok
- facebook
- github
