import sqlite3
import os
from secrets import token_urlsafe
from contextlib import asynccontextmanager, contextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import AnyHttpUrl, BaseModel

DB_NAME = os.getenv("DB_PATH", "database.db")

class ShortenUrlCreate(BaseModel):
    url: AnyHttpUrl

class ShortenUrlItem(BaseModel):
    short_id: str
    full_url: str

def init_db():
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()

def generate_short_id() -> str:
    return token_urlsafe(6)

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

@app.post("/shorten", response_model=ShortenUrlItem, status_code=201)
def shorten_url(data: ShortenUrlCreate):
    with db_connection() as conn:
        str_url = str(data.url)
        while True:
            short_id = generate_short_id()
            cursor = conn.execute("""
                INSERT INTO urls (short_id, full_url)
                VALUES (?, ?)
                ON CONFLICT(short_id) DO NOTHING
            """, (short_id, str_url))
            if cursor.rowcount == 1:
                break
        conn.commit()

        return ShortenUrlItem(short_id=short_id, full_url=str_url)

@app.get("/{short_id}", status_code=302)
def get_short_url(short_id: str):
    with db_connection() as conn:
        cursor = conn.execute("""
            SELECT short_id, full_url FROM urls WHERE short_id = ?
        """, (short_id, ))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Item not found")
        return RedirectResponse(url=row["full_url"], status_code=302)

@app.get("/stats/{short_id}", response_model=ShortenUrlItem)
def get_short_url_data(short_id: str):
    with db_connection() as conn:
        cursor = conn.execute("""
            SELECT short_id, full_url FROM urls WHERE short_id = ?
        """, (short_id, ))
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Item not found")
        return dict(row)

