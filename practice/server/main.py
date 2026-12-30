import json
import traceback
from collections.abc import Iterator
from dataclasses import asdict
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from agent.assistant import answer
from people import EMPLOYEES

app = FastAPI()

ERROR = "Something went wrong. Look in the server terminal."


class HistoryMessage(BaseModel):
    role: Literal["user", "agent"]
    text: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[HistoryMessage] = []  # the conversation so far, oldest first
    employee: str  # who is asking. A real app takes this from the login instead.


@app.get("/api/employees")
def list_employees() -> list[dict]:
    return [asdict(person) for person in EMPLOYEES.values()]


@app.post("/api/chat")
def chat(request: ChatRequest) -> StreamingResponse:
    employee = EMPLOYEES.get(request.employee)
    if employee is None:
        raise HTTPException(404, "Unknown employee")
    history = [message.model_dump() for message in request.history]
    return send(answer(request.message, employee, history))


# Streams the events to the page while they happen, one JSON object per line.
def send(events: Iterator[dict]) -> StreamingResponse:
    def lines() -> Iterator[str]:
        try:
            for event in events:
                yield json.dumps(event) + "\n"
        except Exception:
            traceback.print_exc()  # the details go to the terminal
            yield json.dumps({"type": "error", "error": ERROR}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")


# Any error we didn't expect ends up here. The details go to the terminal.
@app.exception_handler(Exception)
def unexpected_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=500, content={"error": ERROR})
