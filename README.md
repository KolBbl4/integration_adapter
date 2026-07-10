fast1C — REST API адаптер для интеграции с 1С
===============================================

Назначение
----------
Сервис-шлюз, который принимает JSON-заказы от внешних систем,
преобразует их в XML и отправляет в 1С. Вся цепочка аудируется
в PostgreSQL.

Стек технологий
--------------
- FastAPI (веб-фреймворк)
- PostgreSQL + SQLAlchemy 2.0 (асинхронный ORM)
- Pydantic (валидация схем)
- httpx (асинхронный HTTP-клиент для 1С)
- Uvicorn (ASGI-сервер)
- pytest + pytest-asyncio (тестирование)

Структура проекта
----------------
integration_adapter/
  app/
    main.py              — точка входа, создание FastAPI app
    core/
      __init__.py        — экспорт settings, engine, AsyncSessionLocal
      config.py          — загрузка переменных окружения (pydantic-settings)
      database.py        — асинхронный движок и фабрика сессий SQLAlchemy
      security.py        — проверка API-ключа из заголовка
      logging.py         — настройка логгера
      exceptions.py      — глобальный обработчик ошибок
    models/
      __init__.py        — экспорт AuditLog, Base
      base.py            — базовый класс SQLAlchemy (DeclarativeBase)
      audit_log.py       — модель AuditLog (таблица audit_logs)
    schemas/
      request.py         — Pydantic схема входящего заказа (OrderRequest)
      response.py        — Pydantic схема ответов API
    services/
      transformer.py     — преобразование JSON -> XML
      integrator.py      — отправка XML в 1С через httpx
      audit_service.py   — запись аудита в БД
    api/
      deps.py            — зависимости FastAPI (get_db_session, get_api_key)
      v1/
        endpoints.py     — POST /api/v1/integrate
        status.py        — GET  /api/v1/status/{request_id}
  tests/
    conftest.py          — фикстуры (БД SQLite in-memory, тестовый клиент)
    test_integration.py  — 7 тестов (401, 422, успех, ошибка 1С, статус)
  .env                   — конфигурация окружения
  requirements.txt       — зависимости

Как запустить
-------------
1. Установить зависимости:
   cd integration_adapter
   pip install -r requirements.txt

2. Настроить .env (файл уже создан):
   DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/adapter
   API_KEYS={"test-key": "client1"}
   ONEC_API_URL=http://localhost:8080/hs/Integration
   ONEC_API_KEY=secret
   LOG_LEVEL=INFO

3. Убедиться, что PostgreSQL запущен и база adapter создана.
   Таблицы создаются автоматически при старте приложения.

4. Запустить сервер:
   uvicorn app.main:app --reload --port 8000

   Документация (Swagger): http://localhost:8000/docs

Как запустить тесты
------------------
   cd integration_adapter
   pip install -r requirements.txt
   pytest tests/ -v

   Тесты используют SQLite in-memory — PostgreSQL не требуется.

Запуск через Docker (опционально)
---------------------------------
Создать docker/docker-compose.yml:
   services:
     db:
       image: postgres:15
       environment:
         POSTGRES_USER: postgres
         POSTGRES_PASSWORD: postgres
         POSTGRES_DB: adapter
       ports:
         - "5432:5432"

   docker-compose -f docker/docker-compose.yml up -d

Миграции БД (Alembic, опционально)
----------------------------------
   cd integration_adapter
   alembic init alembic
   # настроить alembic.ini (sqlalchemy.url из .env)
   # создать миграцию: alembic revision --autogenerate -m "init"
   # применить: alembic upgrade head
   # затем отключить create_all в main.py (lifespan)

Примеры запросов
----------------
1. Отправить заказ:
   curl -X POST http://localhost:8000/api/v1/integrate ^
     -H "Content-Type: application/json" ^
     -H "api-key: test-key" ^
     -d "{\"order_number\": \"ORD-001\", \"customer_name\": \"Иван Петров\", \"items\": [{\"product_code\": \"P-100\", \"quantity\": 2, \"price\": 1500.50}], \"total\": 3001.00}"

2. Проверить статус:
   curl http://localhost:8000/api/v1/status/{request_id}

Поток обработки запроса
-----------------------
1. Проверка API-ключа (заголовок api-key)
2. Валидация JSON по схеме OrderRequest (Pydantic)
3. Создание записи в audit_logs со status="pending"
4. Преобразование JSON в XML (transformer.json_to_xml)
5. Отправка XML в 1С (integrator.send_to_1c)
6. Обновление записи: status="success"/"error", код ответа, тело ответа
7. Возврат клиенту: request_id, status, message
