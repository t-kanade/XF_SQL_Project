#!/usr/bin/env python3
"""FastAPI web shell for the QASys fire-plan query agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from qasys_agent.config import ConfigError, PROJECT_ROOT, load_settings
from qasys_agent.runner import run_healthcheck, run_question_events


WEB_DIR = PROJECT_ROOT / "web"


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


app = FastAPI(title="灭火预案智能查询", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    try:
        settings = load_settings()
        return run_healthcheck(settings)
    except ConfigError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/query")
def query(request: QueryRequest) -> StreamingResponse:
    try:
        settings = load_settings()
    except ConfigError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    def event_stream():
        for event in run_question_events(settings=settings, question=request.question):
            yield json.dumps(event, ensure_ascii=False) + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)
