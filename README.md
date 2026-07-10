# fast1C — REST API адаптер для интеграции с 1С

Сервис-шлюз (middleware) для приёма JSON-заказов от внешних систем, их преобразования в XML и отправки в **1С:Предприятие** с полным аудитом всех операций в базе данных.

---

## Содержание

- [Назначение](#назначение)
- [Архитектура](#архитектура)
- [Стек технологий](#стек-технологий)
- [Структура проекта](#структура-проекта)
- [Быстрый старт](#быстрый-старт)
  - [Установка зависимостей](#1-установка-зависимостей)
  - [Настройка базы данных](#2-настройка-базы-данных)
  - [Запуск сервера](#3-запуск-сервера)
- [Конфигурация (.env)](#конфигурация-env)
- [API](#api)
  - [POST /api/v1/integrate — отправка заказа](#post-apiv1integrate--отправка-заказа)
  - [GET /api/v1/status/{request_id} — проверка статуса](#get-apiv1statusrequest_id--проверка-статуса)
- [Поток обработки запроса](#поток-обработки-запроса)
- [Примеры запросов (curl)](#примеры-запросов-curl)
- [Примеры использования в Postman](#примеры-использования-в-postman)
- [Тестирование](#тестирование)
- [Запуск через Docker](#запуск-через-docker)
- [Миграции БД (Alembic)](#миграции-бд-alembic)
- [Обработка ошибок](#обработка-ошибок)
- [Разработка на Windows](#разработка-на-windows)
- [Сценарии использования](#сценарии-использования)
  - [Интернет-магазин → 1С:Управление торговлей](#сценарий-1-интернет-магазин--1суправление-торговлей)
  - [Мобильное приложение курьера → 1С:Бухгалтерия](#сценарий-2-мобильное-приложение-курьера--1сбухгалтерия)
  - [B2B-интеграция нескольких систем](#сценарий-3-b2b-интеграция-нескольких-систем)
  - [Асинхронная очередь (перспективная доработка)](#сценарий-4-асинхронная-очередь-перспективная-доработка)

---

## Назначение

**Проблема:** Внешние системы (сайты, CRM, мобильные приложения) работают с JSON (REST API), а 1С ожидает XML в определённом формате. Без шлюза каждую систему приходится интегрировать с 1С отдельно.

**Решение:** fast1C — единая точка входа, которая:

1. Принимает JSON-заказы от любых внешних систем
2. Аутентифицирует отправителя по API-ключу
3. Валидирует входящие данные (Pydantic)
4. Преобразует JSON в XML-формат, понятный 1С
5. Отправляет XML в 1С по HTTP
6. Сохраняет полный аудит всей цепочки в базу данных
7. Позволяет отследить статус любого запроса по его ID

---

## Архитектура

```
┌──────────────┐     JSON      ┌──────────────────┐     XML      ┌──────────────┐
│  Внешняя     │ ────────────►  │    fast1C API    │ ────────────► │  1С:Предпри-  │
│  система     │   POST         │  FastAPI сервер  │   HTTP POST  │  ятие         │
│  (сайт, CRM, │   /integrate   │  :8001           │              │  :8080        │
│  приложение) │ ◄──────────── │                  │ ◄─────────── │               │
│              │   request_id   │                  │    ответ     │               │
└──────────────┘               └────────┬─────────┘              └──────────────┘
                                        │
                                        ▼
                               ┌──────────────────┐
                               │   PostgreSQL /    │
                               │   SQLite          │
                               │   (аудит запросов)│
                               └──────────────────┘
```

**Ключевые принципы:**
- Асинхронность на всех уровнях (FastAPI + SQLAlchemy async + httpx)
- Централизованный аудит — каждый запрос логируется от начала до конца
- Идемпотентность — каждый запрос получает уникальный `request_id`
- Graceful error handling — ошибки сохраняются в аудит и возвращаются клиенту

---

## Стек технологий

| Компонент | Технология | Назначение |
|---|---|---|
| **Веб-фреймворк** | [FastAPI](https://fastapi.tiangolo.com/) | REST API, автодокументация Swagger |
| **ASGI-сервер** | [Uvicorn](https://www.uvicorn.org/) | Запуск FastAPI, поддержка async/await |
| **ORM** | [SQLAlchemy 2.0](https://www.sqlalchemy.org/) (async) | Работа с БД через Python-объекты |
| **База данных** | PostgreSQL (asyncpg) / SQLite (aiosqlite) | Хранение аудита |
| **Валидация** | [Pydantic v2](https://docs.pydantic.dev/) | Валидация JSON, генерация OpenAPI-схем |
| **HTTP-клиент** | [httpx](https://www.python-httpx.org/) | Асинхронная отправка XML в 1С |
| **Конфигурация** | [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | Загрузка .env |
| **Миграции** | [Alembic](https://alembic.sqlalchemy.org/) (опционально) | Управление схемой БД |
| **Тестирование** | pytest + pytest-asyncio | Модульные тесты |

---

## Структура проекта

```
integration_adapter/
├── .env                          # Конфигурация окружения
├── requirements.txt              # Зависимости Python
├── app/
│   ├── main.py                   # Точка входа: FastAPI app + lifespan
│   │
│   ├── core/                     # Ядро приложения
│   │   ├── __init__.py           # Экспорт (settings, engine, AsyncSessionLocal)
│   │   ├── config.py             # Pydantic Settings (загрузка из .env)
│   │   ├── database.py           # Асинхронный движок + фабрика сессий
│   │   ├── security.py           # Аутентификация по API-ключу
│   │   ├── logging.py            # Настройка логирования в stdout
│   │   └── exceptions.py         # Глобальный обработчик ошибок (500)
│   │
│   ├── models/                   # SQLAlchemy модели
│   │   ├── __init__.py           # Экспорт (AuditLog, Base)
│   │   ├── base.py               # Базовый DeclarativeBase
│   │   └── audit_log.py          # Модель AuditLog (таблица audit_logs)
│   │
│   ├── schemas/                  # Pydantic схемы
│   │   ├── request.py            # OrderItem, OrderRequest (входные данные)
│   │   └── response.py           # IntegrateResponse, StatusResponse (ответы)
│   │
│   ├── services/                 # Бизнес-логика
│   │   ├── __init__.py           # Импорт всех сервисов
│   │   ├── transformer.py        # JSON → XML
│   │   ├── integrator.py         # HTTP-отправка в 1С
│   │   └── audit_service.py      # Запись аудита в БД
│   │
│   └── api/                      # Эндпоинты
│       ├── deps.py               # Зависимости FastAPI (get_db_session, get_api_key)
│       └── v1/
│           ├── endpoints.py      # POST /api/v1/integrate
│           └── status.py         # GET  /api/v1/status/{request_id}
│
├── tests/                        # Тесты
│   ├── conftest.py               # Фикстуры (SQLite in-memory, тестовый клиент)
│   └── test_integration.py       # 7 тестов
│
├── docker/                       # Docker (опционально)
│   └── docker-compose.yml        # PostgreSQL в контейнере
│
└── alembic/                      # Миграции (опционально)
    └── versions/                 # Файлы миграций
```

---

## Быстрый старт

### 1. Установка зависимостей

```powershell
cd integration_adapter
pip install -r requirements.txt
```

### 2. Настройка базы данных

**Вариант A — SQLite (для разработки, ничего устанавливать не нужно):**

Файл `.env` уже настроен на SQLite:
```ini
DATABASE_URL=sqlite+aiosqlite:///./app.db
```

База данных `app.db` создаётся автоматически при первом запуске.

**Вариант B — PostgreSQL (для продакшена):**

Изменить `.env`:
```ini
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/adapter
```

Убедиться, что PostgreSQL запущен и база `adapter` существует. Таблицы создаются автоматически.

**Быстрый запуск PostgreSQL через Docker:**
```powershell
docker run -d --name pg-fast1c ^
  -e POSTGRES_USER=postgres ^
  -e POSTGRES_PASSWORD=postgres ^
  -e POSTGRES_DB=adapter ^
  -p 5432:5432 ^
  postgres:15
```

### 3. Запуск сервера

```powershell
uvicorn app.main:app --reload --port 8001
```

**Swagger UI:** [http://localhost:8001/docs](http://localhost:8001/docs)  
**ReDoc:** [http://localhost:8001/redoc](http://localhost:8001/redoc)

---

## Конфигурация (.env)

| Переменная | Значение по умолчанию | Обязательная | Описание |
|---|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./app.db` | Да | Строка подключения к БД |
| `API_KEYS` | `{"test-key": "client1"}` | Да | JSON-словарь `{ключ: имя_клиента}` |
| `ONEC_API_URL` | `http://localhost:8080/hs/Integration` | Да | URL HTTP-сервиса 1С |
| `ONEC_API_KEY` | `secret` | Да | Ключ для аутентификации в 1С |
| `LOG_LEVEL` | `INFO` | Нет | Уровень логирования (DEBUG, INFO, WARNING, ERROR) |

**Пример `.env` для PostgreSQL:**
```ini
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/adapter
API_KEYS={"key-site": "internet-shop", "key-mobile": "courier-app", "key-partner": "b2b-partner"}
ONEC_API_URL=https://1c.company.ru/hs/Integration
ONEC_API_KEY=super-secret-key
LOG_LEVEL=DEBUG
```

---

## API

### POST /api/v1/integrate — отправка заказа

Принимает JSON-заказ, преобразует в XML, отправляет в 1С.

**Заголовки:**

| Поле | Тип | Обязательный | Описание |
|---|---|---|---|
| `api-key` | string | Да | Ключ аутентификации |
| `Content-Type` | string | Да | `application/json` |

**Тело запроса (JSON):**

```json
{
  "order_number": "ORD-001",
  "customer_name": "Иван Петров",
  "items": [
    {
      "product_code": "P-100",
      "quantity": 2,
      "price": 1500.50
    }
  ],
  "total": 3001.00
}
```

**Поля:**

| Поле | Тип | Обязательное | Описание |
|---|---|---|---|
| `order_number` | string | Да | Номер заказа |
| `customer_name` | string | Да | Имя клиента |
| `items` | array | Да | Список товаров |
| `items[].product_code` | string | Да | Артикул товара |
| `items[].quantity` | integer | Да | Количество |
| `items[].price` | number | Да | Цена за единицу |
| `total` | number | Да | Общая сумма |

**Успешный ответ (200):**

```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "success",
  "message": "Integration completed"
}
```

**Ответ при ошибке 1С (200 — запрос выполнен, но 1С вернула ошибку):**

```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "error",
  "message": "Integration completed"
}
```

### GET /api/v1/status/{request_id} — проверка статуса

**Параметры пути:**

| Параметр | Тип | Описание |
|---|---|---|
| `request_id` | UUID (string) | ID запроса, полученный из POST /integrate |

**Успешный ответ (200):**

```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "success",
  "created_at": "2026-07-08T12:00:00Z",
  "response_status": 200,
  "error_message": null,
  "xml_preview": "<Order><Number>ORD-001</Number><CustomerName>..."
}
```

**Поля ответа:**

| Поле | Тип | Описание |
|---|---|---|
| `request_id` | string | ID запроса |
| `status` | string | `pending`, `success` или `error` |
| `created_at` | datetime | Дата и время создания запроса |
| `response_status` | integer | HTTP-код ответа от 1С |
| `error_message` | string | Текст ошибки (если есть) |
| `xml_preview` | string | Первые 200 символов отправленного XML |

---

## Поток обработки запроса

```
Клиент                     fast1C                          1С               PostgreSQL
  │                          │                             │                   │
  │  POST /integrate         │                             │                   │
  │  JSON + api-key          │                             │                   │
  ├─────────────────────────►│                             │                   │
  │                          │  ┌─────────────────────┐    │                   │
  │                          │  │ 1. Проверка ключа   │    │                   │
  │                          │  │    → 401 если       │    │                   │
  │                          │  │    неверный/отсутст. │    │                   │
  │                          │  └─────────────────────┘    │                   │
  │                          │                             │                   │
  │                          │  ┌─────────────────────┐    │                   │
  │                          │  │ 2. Валидация JSON   │    │                   │
  │                          │  │    → 422 если       │    │                   │
  │                          │  │    невалидные поля   │    │                   │
  │                          │  └─────────────────────┘    │                   │
  │                          │                             │                   │
  │                          │  ┌─────────────────────┐    │                   │
  │                          │  │ 3. AuditLog         │    │                   │
  │                          │  │    status = pending  ├──────────────────────►│
  │                          │  └─────────────────────┘    │                   │
  │                          │                             │                   │
  │                          │  ┌─────────────────────┐    │                   │
  │                          │  │ 4. JSON → XML       │    │                   │
  │                          │  └─────────────────────┘    │                   │
  │                          │                             │                   │
  │                          │  ┌─────────────────────┐    │                   │
  │                          │  │ 5. POST XML в 1С    │    │                   │
  │                          ├────────────────────────────►│                   │
  │                          │  └─────────────────────┘    │                   │
  │                          │                             │                   │
  │                          │  ┌─────────────────────┐    │                   │
  │                          │  │ 6. Ответ от 1С      │    │                   │
  │                          │◄────────────────────────────┤                   │
  │                          │  └─────────────────────┘    │                   │
  │                          │                             │                   │
  │                          │  ┌─────────────────────┐    │                   │
  │                          │  │ 7. AuditLog         │    │                   │
  │                          │  │    success / error   ├──────────────────────►│
  │                          │  └─────────────────────┘    │                   │
  │                          │                             │                   │
  │  {request_id, status}    │                             │                   │
  │◄─────────────────────────┤                             │                   │
  │                          │                             │                   │
```

---

## Примеры запросов (curl)

### Отправка заказа

```powershell
curl -X POST http://localhost:8001/api/v1/integrate ^
  -H "Content-Type: application/json" ^
  -H "api-key: test-key" ^
  -d "{\"order_number\": \"ORD-001\", \"customer_name\": \"Иван Петров\", \"items\": [{\"product_code\": \"P-100\", \"quantity\": 2, \"price\": 1500.50}], \"total\": 3001.00}"
```

### Проверка статуса (замените UUID на полученный)

```powershell
curl http://localhost:8001/api/v1/status/550e8400-e29b-41d4-a716-446655440000
```

---

## Примеры использования в Postman

### POST /api/v1/integrate

| Параметр | Значение |
|---|---|
| **Method** | `POST` |
| **URL** | `http://localhost:8001/api/v1/integrate` |
| **Header** | `api-key: test-key` |
| **Header** | `Content-Type: application/json` |
| **Body** (raw JSON) | См. ниже |

```json
{
  "order_number": "ORD-001",
  "customer_name": "Иван Петров",
  "items": [
    {
      "product_code": "P-100",
      "quantity": 2,
      "price": 1500.50
    }
  ],
  "total": 3001.00
}
```

### Сценарии для тестирования ошибок

| Сценарий | Method | URL | Header `api-key` | Body | Ожидаемый код |
|---|---|---|---|---|---|
| Нет ключа | POST | `/api/v1/integrate` | *(отсутствует)* | валидный JSON | **401** |
| Неверный ключ | POST | `/api/v1/integrate` | `wrong-key` | валидный JSON | **401** |
| Невалидное тело | POST | `/api/v1/integrate` | `test-key` | `{"invalid": true}` | **422** |
| Статус не найден | GET | `/api/v1/status/00000000-0000-0000-0000-000000000000` | — | — | **404** |

---

## Тестирование

```powershell
cd integration_adapter
pip install -r requirements.txt
pytest tests/ -v
```

**Тесты используют SQLite in-memory** — PostgreSQL не требуется.

### Покрытие тестов (7 тестов)

| Тест | Что проверяет |
|---|---|
| `test_missing_api_key` | Запрос без API-ключа → 401 |
| `test_invalid_api_key` | Запрос с неверным ключом → 401 |
| `test_invalid_json_body` | Невалидный JSON → 422 (Pydantic validation) |
| `test_successful_integration` | 1С ответила 200 → status="success" |
| `test_integration_1c_error` | 1С ответила 500 → status="error" |
| `test_get_status_not_found` | Несуществующий ID → 404 |
| `test_get_status_success` | После успешной интеграции статус возвращает корректные данные |

### Архитектура тестов

- **`conftest.py`**: фикстуры `engine` (SQLite in-memory), `db_session` (сессия на тест), `client` (httpx AsyncClient с ASGITransport)
- **Mock внешнего API**: вызов `integrator.send_to_1c` подменяется через `unittest.mock.patch`
- **Dependency Override**: `get_db_session` подменяется на тестовую сессию SQLite

```python
with patch("app.services.integrator.send_to_1c") as mock_send:
    mock_send.return_value = (200, "<Response>OK</Response>")
    response = await client.post("/api/v1/integrate", json=VALID_PAYLOAD, headers={"api-key": API_KEY})
```

---

## Запуск через Docker

### Docker Compose для PostgreSQL

Создать `docker/docker-compose.yml`:

```yaml
version: '3.8'
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: adapter
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

Запуск:

```powershell
docker-compose -f docker/docker-compose.yml up -d
```

После запуска контейнера изменить `.env`:
```ini
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/adapter
```

---

## Миграции БД (Alembic)

По умолчанию таблицы создаются автоматически в `lifespan` (см. `main.py`). Для продакшена рекомендуется использовать миграции:

```powershell
# Инициализация
cd integration_adapter
alembic init alembic

# Настройка alembic.ini: указать sqlalchemy.url из .env

# Создать миграцию
alembic revision --autogenerate -m "init"

# Применить
alembic upgrade head

# Отключить create_all в main.py (удалить из lifespan)
```

---

## Обработка ошибок

### Уровни обработки

1. **Pydantic validation (422)** — автоматически, если JSON не соответствует схеме
2. **Аутентификация (401)** — если API-ключ отсутствует или неверный
3. **Бизнес-логика (500)** — ошибки при отправке в 1С (недоступен сервер, таймаут, ошибка соединения)
4. **Глобальный обработчик** — ловит все необработанные исключения, логирует и возвращает 500

### Что сохраняется в аудит при ошибке

Даже если 1С недоступна или произошла любая другая ошибка, запись в `audit_logs`:
- Получает статус `error`
- Сохраняет полный текст ошибки в `error_message`
- Сохраняет сгенерированный XML (если успел создаться)

### Типичные ошибки

| Ситуация | HTTP-код | Сообщение |
|---|---|---|
| Нет заголовка `api-key` | 401 | `Invalid or missing API key` |
| Неверный `api-key` | 401 | `Invalid or missing API key` |
| Отсутствуют обязательные поля | 422 | `Field required` (список полей) |
| 1С недоступна (Connection refused) | 500 | `Integration failed` |
| 1С вернула ошибку (500) | 200 | `Integration completed` (status="error") |

---

## Разработка на Windows

### PowerShell особенности

- Последовательное выполнение: `cmd1; if ($?) { cmd2 }` (нет `&&`)
- Продолжение строки в curl: символ `^` (не `\`)
- Пути: использовать `\` в PowerShell, `/` в Python-коде

### Поиск и освобождение порта

```powershell
# Найти процесс на порту 8000
netstat -ano | findstr :8000

# Завершить процесс по PID
taskkill /PID 12345 /F
```

### Виртуальное окружение

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## Сценарии использования

### Сценарий 1: Интернет-магазин → 1С:Управление торговлей

**Задача:** При оформлении заказа на сайте данные должны мгновенно попасть в 1С для резервирования товара.

**Решение:** Сайт отправляет POST-запрос в fast1C при каждом оформлении заказа.

```python
# Код на стороне сайта (Python)
import httpx

def send_order(order: dict) -> str:
    payload = {
        "order_number": order["id"],
        "customer_name": order["customer_name"],
        "items": [
            {"product_code": item["sku"], "quantity": item["qty"], "price": item["price"]}
            for item in order["items"]
        ],
        "total": order["total"],
    }
    response = httpx.post(
        "http://localhost:8001/api/v1/integrate",
        json=payload,
        headers={"api-key": "site-api-key"},
        timeout=10.0,
    )
    response.raise_for_status()
    return response.json()["request_id"]
```

### Сценарий 2: Мобильное приложение курьера → 1С:Бухгалтерия

**Задача:** Курьер создаёт возврат товара через мобильное приложение, данные должны попасть в 1С, курьер — получить подтверждение.

**Решение:** Мобильное приложение вызывает API, получает `request_id`, затем проверяет статус.

```kotlin
// Код на стороне мобильного приложения (Kotlin, схематично)
suspend fun createReturn(order: ReturnOrder): String {
    val response = httpClient.post("https://api.company.com/api/v1/integrate") {
        header("api-key", "mobile-key")
        setBody(ReturnRequest(
            orderNumber = order.number,
            customerName = order.customer,
            items = order.items.map { ReturnItem(it.code, it.qty, it.price) },
            total = order.total
        ))
    }
    val requestId = response.body<IntegrateResponse>().requestId

    // Проверка статуса через 2 секунды
    delay(2000)
    val status = httpClient.get("https://api.company.com/api/v1/status/$requestId") {
        header("api-key", "mobile-key")
    }.body<StatusResponse>()

    return status.status
}
```

### Сценарий 3: B2B-интеграция нескольких систем

**Задача:** Три разных источника заказов (сайт, телефонные заказы, API партнёров) отправляют данные в одну 1С. Нужно различать источники и управлять доступом.

**Решение:** Каждая система использует свой API-ключ. В аудите фиксируется `client_id`.

```ini
# .env
API_KEYS={"site-key": "internet-shop", "phone-key": "call-center", "partner-key": "b2b-partner"}
```

**Преимущества:**
- Можно отозвать доступ для конкретной системы, удалив её ключ
- Аналитика: сколько заказов от каждой системы
- Быстрое выявление источника ошибок

```sql
-- Пример SQL-запроса для аналитики
SELECT client_id, status, COUNT(*)
FROM audit_logs
GROUP BY client_id, status;
```

### Сценарий 4: Асинхронная очередь (перспективная доработка)

**Текущая архитектура (синхронная):**
```
Клиент ──POST──→ fast1C ──запрос──→ 1С ──ответ──→ fast1C ──response──→ Клиент
```

Клиент ждёт ответа от 1С. Если 1С медленная — клиент ждёт долго.

**С доработкой (через Celery + Redis):**
```
Клиент ──POST──→ fast1C → Redis (очередь) → Worker → 1С
                  ↓                              ↑
            status=pending                 status=success
                  ↓
GET /status ──→ status=success (когда worker завершил)
```

**Преимущества:**
- Клиент получает `request_id` за миллисекунды
- Очередь буферизует запросы при недоступности 1С
- Worker автоматически повторяет отправку при ошибке
- Возможна приоритизация заказов

---

## Лицензия

Проект создан в учебных/демонстрационных целях.
