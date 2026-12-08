import sqlite3
import os
from contextlib import asynccontextmanager, contextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_NAME = os.getenv("DB_PATH", "database.db")

class ToDoCreate(BaseModel):
    title: str
    description: str | None = None
    completed: bool = False

class ToDoItem(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool

def init_db():
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.commit()
    finally:
        conn.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


@contextmanager
def db_connection():
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.row_factory = sqlite3.Row
        yield conn
    finally:
        conn.close()


app = FastAPI(lifespan=lifespan)

@app.post("/items", response_model=ToDoItem, status_code=201)
def create_todo(todo: ToDoCreate):
    with db_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO todos (title, description, completed)
            VALUES (?, ?, ?)
        """,
        (todo.title, todo.description, todo.completed))
        conn.commit()
        item_id = cursor.lastrowid
        return dict(todo, id=item_id)

@app.get("/items", response_model=list[ToDoItem])
def get_todos():
    with db_connection() as conn:
        cursor = conn.execute("""
            SELECT id, title, description, completed FROM todos
        """)
        rows = cursor.fetchall()
        return [dict(row, completed=bool(row["completed"])) for row in rows]

@app.get("/items/{item_id}", response_model=ToDoItem)
def get_todo(item_id: int):
    with db_connection() as conn:
        cursor = conn.execute("""
            SELECT id, title, description, completed FROM todos WHERE id = ?
        """, (item_id, ))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Item not found")
        return dict(row, completed=bool(row["completed"]))


@app.put("/items/{item_id}", response_model=ToDoItem)
def update_todo(item_id: int, todo: ToDoCreate):
    with db_connection() as conn:
        cursor = conn.execute("""
            UPDATE todos
            SET title = ?, description = ?, completed = ?
            WHERE id = ?
        """, (todo.title, todo.description, todo.completed, item_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
        conn.commit()
        return dict(todo, id=item_id)


@app.delete("/items/{item_id}", status_code=204)
def delete_todo(item_id: int):
    with db_connection() as conn:
        cursor = conn.execute("""
            DELETE FROM todos WHERE id = ?
        """, (item_id, ))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
