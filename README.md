# LangGraph Meal Multi-Agent System

Мультиагентная система для генерации блюд по запасам пользователя из PostgreSQL (через Django), с AI-поиском рецептов в интернете и fallback-веткой рецептов с докупкой продуктов.

## Сервисы

- `db`: PostgreSQL
- `django`: API инвентаря пользователя (`/api/inventory/{user_id}/`)
- `langgraph`: оркестрация агентов и маршрутизация (`/chat`, `/chat/stream`)
- `frontend`: React чат и визуализация выполнения узлов

## Быстрый запуск

1. Скопируйте конфиг:

```bash
cp .env.example .env
```

2. Запустите систему:

```bash
docker compose up -d --build
```

`django` контейнер автоматически применяет миграции при старте.

3. Логи:

```bash
docker compose logs -f langgraph
docker compose logs -f frontend
```

4. Остановка:

```bash
docker compose down
```

## API

- `POST /chat` — полный ответ с финальным планом и событиями
- `POST /chat/stream` — SSE-поток событий выполнения + финальный текст
- `GET /health` — healthcheck langgraph сервиса

## Что реализовано

- GraphState и контракты узлов
- `StorageAnalysisAgent` с загрузкой инвентаря из Django API
- `RecipeAnalysisAgent`, `QualityGate` и conditional routing
- `SupplementProductRecipeAgent`
- AI-клиент интернет-поиска рецептов через LLM (`LLM_BASE_URL` + `LLM_API_KEY`)
- `FinalResponse` с секциями «сейчас» и «с докупкой»
- тесты на sparse/enough ветки и конфигурацию
