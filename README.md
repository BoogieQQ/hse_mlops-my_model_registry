# Проектирование Model Registry

## 1. Сущестсвующие проблемы:
- Ручное управление - все манипуляции (загрузка/обновление/удаление) с моделями производятся руками через файловую систему;
- Отсутствие версионирования - версии моделей в названиях папок;
- Нет контроля доступа - любая команда может писать/удалять что и где угодно;
- Нет метаданных - неизвестно, какие данные, какая архитектура модели;
- Нет поиска - нельзя найти модель определенной архитектуры/обученную на определенных данных.


## 2. Требования к системе

### Функциональные требования:
- ФТ 1: Регистрация новых моделей через API;
- ФТ 2: Версионирование моделей;
- ФТ 3: Хранение метаданных (автор, датасет, архитектура, конфиги, метрики);
- ФТ 4: Поиск и фильтрация по метаданным;
- ФТ 5: История изменений и аудит;
- ФТ 6: Frontend UI для удобного листинга/загрузки моделей.

### Нефункциональные требования:
- НФТ 1: Поддержка до $10^5$ моделей;
- НФТ 2: SLA 99.9%;
- НФТ 3: Время ответа API < 200мс;
- НФТ 4: Безопасность - ограничение доступа к операциям на уровне API;
- НФТ 5: Асинхронность - Тяжелые операции не должны блокировать пользовательский запрос.

## 3. Архитектура системы

### Схема
```mermaid
graph TB
  subgraph "Клиенты"
    ml_1[ML‑команда 1] --> |Load/Get| api[API]
    ml_3[ML‑команда 3] --> |Load/Get| api
    ml_180[ML‑команда 180] --> |Load/Get| api
    UI[Frontend<br/>React] --> |Load/Get| api[API]
    inf_service[Сервис<br/>инференса] --> |Load/Get| api[API]
    inf_service[Сервис<br/>инференса] --> |Download| s3[API]
  end

  subgraph "Реестр моделей"
    api --> auth_service[OAuth]
    auth_service --> fast_api[FastAPI]
    fast_api --> sql[(PostgreSQL:<br/>мета данные)]
    fast_api --> redis[(Redis-кэш)]
    fast_api --> s3[(S3:<br/>хранилище моделей)]
  end

  subgraph "Мониторниг"
    fast_api--> clickhouse[Clickhouse:<br/>сбор метрик]
    clickhouse --> grafana[Grafana:<br/>визуализация/алерты]
  end

  subgraph "Автоматическая обработка"
    fast_api-.-> |Генерация события| kafka[Kafka]
    kafka --> val[Валидация]
    kafka --> reload[Версионирование]
    kafka --> audit[Аудит]
    audit --> |log| clickhouse
    val --> |log| clickhouse
    val --> |Успешная<br/>валидация| s3
    val --> |Провалившаяся<br/>валидация| dlq[DLQ]
  end
```

### Обоснование компонент:

| Компонент | Технология | Почему? |
|-----------|------------|--------|
| **API**   | FastAPI    | База асинхроной разработки backend сервисов на python |
| **Метаданные** | PostgreSQL | Продовое решение большинства совеременных IT компаний для работе с реляционными бд |
| **Артефакты** | S3 | Современное облочное объектное хранилище (часто используется для хранения моделей/данных в ML) |
| **Кэш** | Redis | Быстрый доступ к часто используемым моделям |
| **Очереди** | Kafka | Асинхронная валидация, гарантия доставки, аудит |
| **Метрики** | ClickHouse + Grafana | ClickHouse - колоночная бд (актуально для метрик), графана - удобный интерфейс для создания алертов и мониторинга |

Отлично, поехали проектировать API и схему БД в том же простом и понятном стиле.

## 4. Основные ручки API
#### 1. `POST /api/v1/models` - зарегистрировать новую модель
Создает запись о модели без файла
```json
{
  "name":        "my_model_v1",               // Название модели (обязательно)
  "description": "Классификация спама",       // Описание (обязательно)
  "task":        "classification",            // Задача (классификация, регрессия, etc)
  "owner":       "borisov_im",                // Кто создал (обязательно)
}
```
Ответ: 201 Created
```json
{
  "model_id": "<какой-то uuid>",
  "name":     "my_model_v1",
  "created_at": "<Серверное время создания>"
}
```

#### 2. `POST /api/v1/models/{model_id}/versions` - загрузить новую версию
Загружает файл модели и метаданные для конкретной версии. \
Формат: multipart/form-data
- `file`: бинарный файл модели (обязательно)
- `metadata`: json строка вида
```json
{
  "version": "1.2.3",                         // Версия (semver, если нет - генерим)
  "dataset": "my_dataset_v1",                 // Датасет
  "metrics": {                                // Все метрики
    "accuracy": 1.0,
    "f1_score": 1.0
  },
  "framework": "pytorch",                      // Фреймворк (pytorch/tensorflow/catboost/lightgbm/sklearn)
  "config": {                                  // Гиперпараметры
    "learning_rate": 2e-5,
    "batch_size": 32,
    "epochs": 3
  }
}
```

Ответ: 201 Created
```json
{
  "version_id": "<какой-то uuid>",
  "model_id": "{model_id}",
  "version": "1.2.3",
  "status": "uploading"                      // Статус обработки воркером kafka
}
```

#### 3. `GET /api/v1/models` - поиск моделей
Query параметры:
- `name` (string) - поиск по имени
- `task` (string) - фильтр по задаче
- `data` (string) - фильтр по датасету
- `framework` (string) - фильтр по фреймворку модели
- `author` (string) - фильтр по автор
- `min_metric_name` (string) - фильтр по значениям метрик
- `min_metric_values` (float) - фильтр по значениям метрик
- `limit` (int) - сколько записей

Ответ: 200 OK
```json
{
  "total": 156,
  "items": [
    {
      "model_id": "...",
      "name": "...",
      "task": "...",
      "latest_version": "...",
      "created_at": "...",
      "best_metric": {
        "accuracy": "...",
        "f1_score": "..."
      }
    }
  ]
}
```

#### 4. `GET /api/v1/models/{model_id}/versions` - список версий модели
Ответ: список версий с метаданными и метриками.
```json
{
  "model_id": "...",
  "versions": [
    {
      "version_id": "...",
      "version": "...",
      "created_at": "...",
      "author": "...",
      "best_metric": {
        "accuracy": "...",
        "f1_score": "..."
      },
      "status": "active",         // active, archived, uploading, validating
      "download_url": "s3://..."
    }
  ]
}
```

#### 5. `GET /api/v1/versions/{version_id}/download` - скачать файл модели
Ответ: 302 Redirect на временную ссылку в S3 (чтобы не гонять трафик через API).

#### 6. `POST /api/v1/versions/{version_id}/archive` - архивировать версию
Не удаляем, а помечаем как архивную.


### 5. Схема PostgreSQL

#### Таблица `models`
Информация о модели в целом

| Колонка       | Тип         | Описание                          |
|---------------|-------------|-----------------------------------|
| id            | UUID        | Уникальный ID модели              |
| name          | VARCHAR     | Название модели                   |
| description   | TEXT        | Описание                          |
| task          | VARCHAR     | Задача                            |
| created_at    | TIMESTAMP   | Дата создания                     |
| updated_at    | TIMESTAMP   | Последнее обновление              |
| created_by    | VARCHAR     | Кто создал                        |

#### Таблица `model_versions`
Информация о версиях

| Колонка        | Тип          | Описание                          |
|----------------|--------------|-----------------------------------|
| id             | UUID         | Уникальный ID версии              |
| model_id       | UUID         | Ссылка на модель                  |
| version        | VARCHAR      | Версия       |
| s3_path        | VARCHAR      | Путь к файлу в S3                  |
| framework      | VARCHAR      | Фреймворк модели     |
| dataset        | VARCHAR      | На каком датасете обучали          |
| metrics        | JSON         | Метрики модели (accuracy, f1) |
| config         | JSON         | Гиперпараметры                     |
| status         | VARCHAR      | active, archived, uploading, validating      |
| created_at     | TIMESTAMP    | Дата загрузки                      |
| created_by     | VARCHAR      | Кто загрузил                       |
| size_bytes     | BIGINT       | Размер файла                       |

#### Таблица `audit_log`
Для истории изменений (кто, когда, что сделал)

| Колонка    | Тип         | Описание                          |
|------------|-------------|-----------------------------------|
| id         | UUID        | ID события                       |
| user_id    | VARCHAR     | Кто сделал                        |
| action     | VARCHAR     | CREATE, UPDATE, DELETE, ARCHIVE   |
| entity_type| VARCHAR     | model или version                 |
| entity_id  | UUID        | ID модели или версии              |
| old_value  | JSON        | Было (для UPDATE)                 |
| new_value  | JSON        | Стало                             |
| timestamp  | TIMESTAMP   | Когда прозошо изменение           |


### Базовая пеализация
Реализуем самый базовый функционал работы сервиса:
- Загрузка моделей
- Версианирование
- Аудит
- Прикрутим PostgreSQL

Оставим в формете TODO (с указание в нужных местах):
- Подключение к s3 (будем сохранять модели локально)
- Redis
- Kafka
- Graphana + clickhouse


Структура проекта:
```
model_registry/
├── app/
│   ├── main.py                     # FastAPI приложение
│   ├── models.py                   # Pydantic схемы
│   ├── database.py                 # Работа с БД 
│   ├── repositories.py             # Repository слой
│   ├── config.py                   # Файл с конфигурацией (из .env)
│   ├── services.py                 # Бизнес-логика
│   └── routes.py                   # API эндпоинты
├── migrations/                     # SQL миграции
│   ├── 001__init.sql
│   └── 002__audit_trigger.sql
├── .env
├── test_api.sh                     # Базовый пример работы основных ручек api
└── requirements.txt                # Необхождимые для запуска зависимости (с запасом)  
```

#### Запуск из корневой директории
Установка зависимостей
`pip install -r 'requirements.txt'`

Для миграций бд:
- `createdb model_registry`
- `psql -d model_registry -f app/migrations/001_init.sql`
- `psql -d model_registry -f app/migrations/002_audit.sql`

Запуск сервера;
- `python3 app/main.py `

Запуск тестового bash-скрипта:
- `chmod +x test_api.sh`
- `./test_api.sh`
