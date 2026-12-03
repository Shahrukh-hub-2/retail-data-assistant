import os
import secrets
import sqlite3

from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from agent.assistant import route
from agent.sql_tool import generate_sql, is_safe, is_write_request, run_sql
from rag.pipeline import answer as policy_answer, build_index

app = FastAPI(title="Retail Data Assistant")

build_index()

REFUSED = "I can only read data, not change it."
CACHE = {} 
API_KEY = os.getenv("API_KEY", "")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def check_api_key(key: str | None = Security(api_key_header)):
    if not API_KEY or not secrets.compare_digest(key or "", API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")


class Question(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=3, ge=1, le=10)


class AskResponse(BaseModel):
    type: str
    answer: str | None = None
    sources: list[str] = []
    sql: str | None = None
    cached: bool = False


class RunSqlRequest(BaseModel):
    sql: str = Field(min_length=1)
    approved: bool


class RunSqlResponse(BaseModel):
    columns: list[str]
    rows: list[list]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse, dependencies=[Depends(check_api_key)])
def ask(q: Question):
    if is_write_request(q.question):
        return AskResponse(type="refused", answer=REFUSED)

    cache_key = (q.question.strip().lower(), q.top_k)
    if cache_key in CACHE:
        return CACHE[cache_key].model_copy(update={"cached": True})

    try:
        tool = route(q.question)
        if tool == "policy":
            text, sources = policy_answer(q.question, k=q.top_k)
            response = AskResponse(type="policy", answer=text, sources=sources)
            CACHE[cache_key] = response
            return response
        sql = generate_sql(q.question)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"AI service failed: {e}")

    if sql.strip().upper() == "NOT_ALLOWED":
        return AskResponse(type="refused", answer=REFUSED)
    if not is_safe(sql):
        return AskResponse(type="blocked", answer="Only single SELECT queries are allowed.", sql=sql)
    return AskResponse(
        type="sql_approval",
        answer="Please review this SQL. To run it, send it to /run-sql with approved = true.",
        sql=sql,
    )

@app.post("/run-sql", response_model=RunSqlResponse, dependencies=[Depends(check_api_key)])
def run_approved_sql(req: RunSqlRequest):
    if not req.approved:
        raise HTTPException(status_code=400, detail="SQL was not approved.")
    if not is_safe(req.sql):
        raise HTTPException(status_code=400, detail="Only single SELECT queries are allowed.")
    try:
        columns, rows = run_sql(req.sql)
    except sqlite3.Error as e:
        raise HTTPException(status_code=400, detail=f"SQL error: {e}")
    return RunSqlResponse(columns=columns, rows=[list(r) for r in rows])