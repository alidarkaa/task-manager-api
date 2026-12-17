import requests
import sqlite3
import bcrypt

from pathlib import Path
from contextlib import closing
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent


# Подключение базы данных
def get_db():
    conn = sqlite3.connect(BASE_DIR / "users.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Создание таблиц
def init_db():
    with closing(get_db()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                done INTEGER DEFAULT 0 NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task_id INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (task_id) REFERENCES tasks(id)
                    ON DELETE CASCADE
            )
        """)

        conn.commit()


init_db()


# Pydantic-модели
class Task(BaseModel):
    title: str
    done: bool = False


class User(BaseModel):
    username: str
    password: str


class Assignment(BaseModel):
    user_id: int
    task_id: int


# Главная страница
@app.get("/")
def home():
    return {"message": "Task Manager API"}


# HTML-страница
@app.get("/ui")
def frontend():
    return FileResponse(BASE_DIR / "index.html")


# Получить все задачи
@app.get("/api/tasks")
def get_tasks():
    with closing(get_db()) as conn:
        rows = conn.execute(
            "SELECT * FROM tasks"
        ).fetchall()

        return [
            {
                "id": row["id"],
                "title": row["title"],
                "done": bool(row["done"])
            }
            for row in rows
        ]


# Получить одну задачу
@app.get("/api/tasks/{task_id}")
def get_task(task_id: int):
    with closing(get_db()) as conn:
        task = conn.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if task is None:
            raise HTTPException(
                status_code=404,
                detail="Задача не найдена"
            )

        return {
            "id": task["id"],
            "title": task["title"],
            "done": bool(task["done"])
        }


# Создать задачу
@app.post("/api/tasks", status_code=201)
def create_task(task: Task):
    if not task.title.strip():
        raise HTTPException(
            status_code=400,
            detail="Введите название задачи"
        )

    with closing(get_db()) as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, done) VALUES (?, ?)",
            (task.title.strip(), task.done)
        )

        conn.commit()

        return {
            "id": cursor.lastrowid,
            "title": task.title.strip(),
            "done": task.done
        }


# Изменить задачу
@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, task: Task):
    if not task.title.strip():
        raise HTTPException(
            status_code=400,
            detail="Введите название задачи"
        )

    with closing(get_db()) as conn:
        cursor = conn.execute(
            "UPDATE tasks SET title = ?, done = ? WHERE id = ?",
            (task.title.strip(), task.done, task_id)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Задача не найдена"
            )

        conn.commit()

        return {
            "id": task_id,
            "title": task.title.strip(),
            "done": task.done
        }


# Удалить задачу
@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    with closing(get_db()) as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Задача не найдена"
            )

        conn.commit()

        return {"message": "Задача удалена"}


# Регистрация
@app.post("/register")
def register(user: User):
    if not user.username.strip() or not user.password:
        raise HTTPException(
            status_code=400,
            detail="Введите логин и пароль"
        )

    if len(user.password.encode()) > 72:
        raise HTTPException(
            status_code=400,
            detail="Пароль слишком длинный"
        )

    password_hash = bcrypt.hashpw(
        user.password.encode(),
        bcrypt.gensalt()
    ).decode()

    with closing(get_db()) as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (user.username, password_hash)
            )

            conn.commit()

            return {
                "id": cursor.lastrowid,
                "message": "Пользователь создан"
            }

        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=400,
                detail="Пользователь уже существует"
            )


# Проверка пользователя
def check_user(user: User):
    if len(user.password.encode()) > 72:
        return None

    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (user.username,)
        ).fetchone()

    if row and bcrypt.checkpw(
        user.password.encode(),
        row["password_hash"].encode()
    ):
        return row

    return None


# Вход в аккаунт
@app.post("/login")
def login(user: User):
    if not check_user(user):
        raise HTTPException(
            status_code=401,
            detail="Неверный логин или пароль"
        )

    return {"message": "Вы вошли в аккаунт"}


# Получить список пользователей
@app.get("/users")
def get_users():
    with closing(get_db()) as conn:
        rows = conn.execute(
            "SELECT id, username FROM users"
        ).fetchall()

        return [dict(row) for row in rows]


# Получить все назначения
@app.get("/assignments")
def get_assignments():
    with closing(get_db()) as conn:
        rows = conn.execute("""
            SELECT assignments.id,
                   users.id AS user_id,
                   users.username,
                   tasks.id AS task_id,
                   tasks.title
            FROM assignments
            JOIN users ON assignments.user_id = users.id
            JOIN tasks ON assignments.task_id = tasks.id
        """).fetchall()

        return [dict(row) for row in rows]


# Получить одно назначение
@app.get("/assignments/{assignment_id}")
def get_assignment(assignment_id: int):
    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT * FROM assignments WHERE id = ?",
            (assignment_id,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Назначение не найдено"
            )

        return dict(row)


# Назначить задачу пользователю
@app.post("/assignments", status_code=201)
def create_assignment(assignment: Assignment):
    with closing(get_db()) as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO assignments (user_id, task_id) VALUES (?, ?)",
                (assignment.user_id, assignment.task_id)
            )

            conn.commit()

            return {
                "id": cursor.lastrowid,
                "message": "Задача назначена"
            }

        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=404,
                detail="Пользователь или задача не найдены"
            )


# Изменить назначение
@app.put("/assignments/{assignment_id}")
def update_assignment(
    assignment_id: int,
    assignment: Assignment
):
    with closing(get_db()) as conn:
        try:
            cursor = conn.execute(
                "UPDATE assignments SET user_id = ?, task_id = ? WHERE id = ?",
                (
                    assignment.user_id,
                    assignment.task_id,
                    assignment_id
                )
            )

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Назначение не найдено"
                )

            conn.commit()

            return {"message": "Назначение изменено"}

        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=404,
                detail="Пользователь или задача не найдены"
            )


# Удалить назначение
@app.delete("/assignments/{assignment_id}")
def delete_assignment(assignment_id: int):
    with closing(get_db()) as conn:
        cursor = conn.execute(
            "DELETE FROM assignments WHERE id = ?",
            (assignment_id,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Назначение не найдено"
            )

        conn.commit()

        return {"message": "Назначение удалено"}


# Защищённый эндпоинт
@app.post("/protected/tasks")
def protected_tasks(user: Optional[User] = None):
    account = check_user(user) if user else None

    if not account:
        raise HTTPException(
            status_code=401,
            detail="Требуется авторизация"
        )

    with closing(get_db()) as conn:
        rows = conn.execute("""
            SELECT tasks.id, tasks.title, tasks.done
            FROM tasks
            JOIN assignments ON tasks.id = assignments.task_id
            WHERE assignments.user_id = ?
        """, (account["id"],)).fetchall()

        return {
            "username": account["username"],
            "tasks": [
                {
                    "id": row["id"],
                    "title": row["title"],
                    "done": bool(row["done"])
                }
                for row in rows
            ]
        }


# Сторонний API
@app.get("/cat/fact")
def get_cat_fact():
    try:
        response = requests.get(
            "https://catfact.ninja/fact",
            timeout=5
        )

        if response.status_code == 200:
            data = response.json()

            return {
                "fact": data["fact"],
                "length": data["length"]
            }

        raise HTTPException(
            status_code=502,
            detail="Не удалось получить данные"
        )

    except (requests.RequestException, ValueError, KeyError):
        raise HTTPException(
            status_code=502,
            detail="Ошибка подключения к API"
        )