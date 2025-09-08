# Drive Excel QA API

## Обзор
Сервис для чтения Excel-файлов из Google Drive и ответов на вопросы на основе данных таблицы (2 колонки: название инструмента, ссылка). Включает API на FastAPI, интеграцию с Open WebUI и базового ИИ‑агента.

## Архитектура и план (Уровень 1)
- Архитектура
  - Сервис доступа к Google Drive (сервис‑аккаунт, только чтение, скачивание файла по `file_id`).
  - Парсер Excel (`openpyxl`): чтение активного листа или указанного `sheet_name`, извлечение строк (название, ссылка), чтение ячейки.
  - API FastAPI: эндпоинты для списка файлов/предпросмотра/полной выборки и Q&A.
  - Интеграция с Open WebUI: HTTP Tools для вызова API и визуализации.
  - Агент: отвечает по ячейке и по подстроке названия.
- Безопасность
  - Роль сервис‑аккаунта: Drive Viewer. Доступ к файлам через расшаривание папки/файла на email сервис‑аккаунта.
  - Конфигурация через переменные окружения, ключи вне репозитория.
- Этапы
  1) Доступ к Drive; 2) Чтение Excel; 3) API; 4) Интеграция с Open WebUI; 5) Агент; 6) Демонстрация.

## Требования
- Python 3.11+ (рекомендуется 3.11/3.12). Используйте виртуальное окружение.
- GCP сервис‑аккаунт с ролью Drive Viewer и JSON‑ключом.

## Переменные окружения
Создайте файл `.env` либо экспортируйте переменные в систему.

```bash
# пример .env
GOOGLE_SERVICE_ACCOUNT_JSON_PATH=/absolute/path/to/gcp-sa.json
GOOGLE_DRIVE_FOLDER_ID=
OPENWEBUI_BASE_URL=http://localhost:3000
```

Пояснения:
- `GOOGLE_SERVICE_ACCOUNT_JSON_PATH` — путь к JSON ключу сервис‑аккаунта.
- `GOOGLE_DRIVE_FOLDER_ID` — опционально: ограничить поиск файлов конкретной папкой. Пусто — искать по всему Диску, доступному сервис‑аккаунту.
- `OPENWEBUI_BASE_URL` — базовый URL Open WebUI (для справки).

## Настройка Google Drive
1. Создайте сервис‑аккаунт в Google Cloud, выдать роль Drive Viewer.
2. Скачайте JSON‑ключ и сохраните локально (см. переменную `GOOGLE_SERVICE_ACCOUNT_JSON_PATH`).
3. Поделитесь папкой/файлом Excel с email сервис‑аккаунта (как Viewer).

## Быстрый старт (локально, Poetry)
```bash
curl -sSL https://install.python-poetry.org | python3 -
poetry --version
poetry install --no-root

# опционально: загрузить .env в окружение
export $(grep -v '^#' .env | xargs)

poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Важно: убедитесь, что сервер запускается из активированного `.venv`, иначе возможна ошибка `ModuleNotFoundError: No module named 'google'`.

Откройте Swagger UI: `http://localhost:8000/docs`.

## Эндпоинты API
- GET `/health`
- GET `/excel/files`
- GET `/excel/preview/{file_id}?limit=10&sheet_name=...`
- GET `/excel/rows/{file_id}?sheet_name=...`
- POST `/qa/explain_by_cell` — тело: `{ "file_id", "cell", "sheet_name"? }`
- POST `/qa/find_by_name` — тело: `{ "file_id", "question", "max_rows"? }`
 - POST `/agent/answer` — тело: `{ "file_id", "question", "sheet_name"?, "max_rows"? }`

## Примеры запросов
Список файлов:
```bash
curl -s http://localhost:8000/excel/files
```

Предпросмотр первых 10 строк:
```bash
curl -s "http://localhost:8000/excel/preview/<file_id>?limit=10"
```

Все строки листа:
```bash
curl -s "http://localhost:8000/excel/rows/<file_id>"
```

Объяснить инструмент по ячейке (например, A2):
```bash
curl -s -X POST http://localhost:8000/qa/explain_by_cell \
  -H "Content-Type: application/json" \
  -d '{"file_id":"<file_id>","cell":"A2"}'
```

Найти инструмент по названию (подстрока):
```bash
curl -s -X POST http://localhost:8000/qa/find_by_name \
  -H "Content-Type: application/json" \
  -d '{"file_id":"<file_id>","question":"Шахматка бронирования"}'
```

## Open WebUI интеграция (Уровень 2)
1. Создайте HTTP Tool в Open WebUI с базовым URL: `http://localhost:8000`.
2. Настройте вызовы:
   - Визуализация таблицы: `GET /excel/preview/{file_id}` или `GET /excel/rows/{file_id}`.
   - Выбор файла: `GET /excel/files`.
   - Q&A: `POST /qa/explain_by_cell`, `POST /qa/find_by_name`.
   - LLM‑агент: `POST /agent/answer`.
3. Примеры промптов в чате:
   - «Покажи список Excel‑файлов в Google Drive».
   - «Сделай предпросмотр первых 10 строк файла {file_id}».
   - «Объясни инструмент, название которого находится в A2 для файла {file_id}».
   - «Найди инструмент ‘Шахматка бронирования’ в файле {file_id}».

## ИИ‑агент (Уровень 3)
- Возможности
  - По ячейке (`/qa/explain_by_cell`): возвращает «Инструмент: <name>. Ссылка: <url>» и контекст (строка).
  - По названию (`/qa/find_by_name`): ищет по подстроке в колонке «название инструмента» и возвращает первую найденную запись.
  - Полный LLM‑агент (`/agent/answer`):
    - ищет лучшую строку по fuzzy‑поиску (RapidFuzz) среди названий;
    - скачивает страницу по ссылке и извлекает текст (BeautifulSoup);
    - формирует ответ через LLM (OpenAI API или локальный совместимый Chat Completions провайдер — Ollama/Open WebUI), используя контекст из таблицы и страницы.
- Идеи улучшений
  - Fuzzy‑поиск (RapidFuzz), нормализация регистров, обработка опечаток.
  - Кэш скачанных файлов (ETag/TTL), метаданные, инкрементальные обновления.
  - Поддержка Google Sheets API.
  - RAG/обогащение: краткие описания с `realtycalendar.ru`.

### Переменные для LLM
```bash
# OpenAI (по умолчанию)
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini

# Локальный провайдер (Ollama/OpenWebUI совместимый Chat Completions)
# Если нет OPENAI_API_KEY, автоматически используется LOCAL_LLM_BASE_URL
LOCAL_LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.1
```

### Примеры запросов агента
```bash
curl -s -X POST http://localhost:8000/agent/answer \
  -H "Content-Type: application/json" \
  -d '{"file_id":"<file_id>","question":"Объясни инструмент Шахматка бронирования"}'
```

## Формат таблицы
Две колонки: (1) Название инструмента, (2) Ссылка на раздел. По умолчанию читается активный лист, можно задать `sheet_name`.

## Docker (опционально)
Сборка:
```bash
docker build -t drive-excel-qa:latest .
```

Запуск:
```bash
docker run --rm -p 8000:8000 \
  -e GOOGLE_SERVICE_ACCOUNT_JSON_PATH=/run/keys/gcp-sa.json \
  -e GOOGLE_DRIVE_FOLDER_ID= \
  -v $(pwd)/gcp-sa.json:/run/keys/gcp-sa.json:ro \
  drive-excel-qa:latest
```

## Демонстрация на встрече
1. `/excel/files` → выбираем `file_id`.
2. `/excel/preview/{file_id}` → видим две колонки и корректные данные.
3. `/qa/explain_by_cell` и `/qa/find_by_name` → ответы агента по таблице.
4. В Open WebUI: запуск HTTP Tools и получение тех же результатов из чата.

## RAG (поиск по контексту эмбеддингов)
RAG добавляет поиск релевантного контекста по эмбеддингам из таблицы и связанных страниц.

- Построение индекса:
```bash
curl -s -X POST http://localhost:8000/rag/build_index \
  -H "Content-Type: application/json" \
  -d '{
    "file_id":"<file_id>",
    "sheet_name": null,
    "max_rows": 200,
    "fetch_pages": true,
    "chunk_size": 800,
    "chunk_overlap": 100
  }'
```

- Ответ через RAG:
```bash
curl -s -X POST http://localhost:8000/rag/answer \
  -H "Content-Type: application/json" \
  -d '{
    "file_id":"<file_id>",
    "question":"Что такое Шахматка бронирования?",
    "top_k": 5
  }'
```

Переменные:
- `EMBEDDING_MODEL` (OpenAI) или `LOCAL_EMBEDDING_MODEL` (SentenceTransformers) — модель эмбеддингов.
- Индекс сохраняется в каталоге `.rag/` рядом с приложением.

## Технологии и обоснование выбора
- Python 3.11: зрелая экосистема под Excel/LLM, быстрая разработка.
- FastAPI + Uvicorn: быстрый async API, типы, OpenAPI/Swagger.
- Pydantic v2: строгие модели и валидация контрактов API.
- google-api-python-client: официальный SDK для Drive, сервис‑аккаунт без интерактива.
- openpyxl: лёгкий парсер .xlsx, read_only; pandas не нужен для 2 колонок.
- httpx (async): таймауты/редиректы, не блокирует event loop.
- BeautifulSoup + lxml: быстрый и устойчивый парсинг HTML.
- RapidFuzz: производительный fuzzy‑поиск, нет GPL‑зависимостей.
- OpenAI API + локальный провайдер (/v1/chat/completions): гибкость выбора LLM (облако/он‑прем) при одной абстракции.
- Open WebUI HTTP Tools: быстрая интеграция чат‑интерфейса без собственного фронтенда.
- Docker (python:3.11‑slim): воспроизводимость и небольшой образ.
 - Poetry: управление зависимостями и lockfile для воспроизводимых сборок; dev‑группы (например, Ruff); в Docker используется `poetry install --only main`.
 - Ruff: быстрый линтер/форматтер (заменяет flake8+isort+частично black); единый конфиг в `pyproject.toml`.

Примечание: проект использует Poetry и не хранит `requirements.txt`. При необходимости экспортируйте:
```bash
poetry export -f requirements.txt --output requirements.txt --without-hashes
```

## Траблшутинг
- ModuleNotFoundError: No module named 'google'
  - При локальном запуске используйте Poetry: `poetry install`, `poetry run uvicorn ...`.
  - В Docker автоматически ставятся зависимости через Poetry.
- 403 при доступе к файлу в Drive
  - Проверьте, что папка/файл расшарены на email сервис‑аккаунта с правами Viewer.
- Пустой контент страницы
  - Страница может требовать JS‑рендер. В текущей версии используется статический парсинг HTML.

## Линтер
Ruff (PEP8 + импорты):
```bash
poetry run ruff check .
poetry run ruff format .
```
