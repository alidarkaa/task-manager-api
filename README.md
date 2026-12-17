# Task Manager API

REST API для управления задачами и пользователями.

## Технологии

- Python
- FastAPI
- SQLite
- Pydantic
- bcrypt
- HTML, CSS, JavaScript
- Swagger UI
- Requests

## Возможности

- Регистрация и вход пользователей
- Хэширование паролей
- Создание, редактирование и удаление задач
- Назначение задач пользователям
- Хранение данных в SQLite
- Управление задачами через браузер
- Получение случайных фактов о кошках

## База данных

Проект содержит три связанные таблицы:

- users — пользователи
- tasks — задачи
- assignments — назначение задач пользователям

## Как запустить

```bash
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

HTML: http://127.0.0.1:8000/ui

## Endpoints

| Метод | Адрес | Описание |
|---|---|---|
| POST | /register | Регистрация |
| POST | /login | Вход |
| GET | /users | Список пользователей |
| GET | /api/tasks | Список задач |
| GET | /api/tasks/{id} | Получение задачи |
| POST | /api/tasks | Создание задачи |
| PUT | /api/tasks/{id} | Изменение задачи |
| DELETE | /api/tasks/{id} | Удаление задачи |
| GET | /assignments | Список назначений |
| GET | /assignments/{id} | Получение назначения |
| POST | /assignments | Создание назначения |
| PUT | /assignments/{id} | Изменение назначения |
| DELETE | /assignments/{id} | Удаление назначения |
| POST | /protected/tasks | Защищённые данные |
| GET | /cat/fact | Сторонний API |

## Скриншот Swagger

![Swagger UI](swagger.png)

## Автор

Укажи своё имя.

Учебный проект — Demo-day #2.
При разработке использовалась помощь AI.