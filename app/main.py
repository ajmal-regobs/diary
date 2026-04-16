import os
from contextlib import asynccontextmanager
from datetime import datetime

import asyncpg
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field


def build_dsn() -> str:
    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = os.getenv("POSTGRES_DATABASE")
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS diary_entries (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = await asyncpg.create_pool(dsn=build_dsn(), min_size=1, max_size=5)
    async with pool.acquire() as conn:
        await conn.execute(CREATE_TABLE_SQL)
    app.state.pool = pool
    try:
        yield
    finally:
        await pool.close()


app = FastAPI(title="Diary API", lifespan=lifespan)


class EntryIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)


class EntryOut(BaseModel):
    id: int
    title: str
    content: str
    created_at: datetime


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/entries", response_model=EntryOut, status_code=201)
async def add_entry(entry: EntryIn, request: Request):
    row = await request.app.state.pool.fetchrow(
        "INSERT INTO diary_entries (title, content) VALUES ($1, $2) "
        "RETURNING id, title, content, created_at",
        entry.title,
        entry.content,
    )
    return dict(row)


@app.get("/entries", response_model=list[EntryOut])
async def list_entries(request: Request):
    rows = await request.app.state.pool.fetch(
        "SELECT id, title, content, created_at FROM diary_entries ORDER BY created_at DESC"
    )
    return [dict(r) for r in rows]


@app.delete("/entries/{entry_id}", status_code=204)
async def remove_entry(entry_id: int, request: Request):
    result = await request.app.state.pool.execute(
        "DELETE FROM diary_entries WHERE id = $1", entry_id
    )
    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Entry not found")
