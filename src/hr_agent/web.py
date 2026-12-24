"""Local web page and JSON endpoint."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .agent import HRAgent

PAGE = Path(__file__).parent / "static" / "index.html"


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


def create_app(agent: HRAgent) -> FastAPI:
    app = FastAPI(title="HR policy agent (fictional)")

    @app.get("/", include_in_schema=False)
    def page() -> FileResponse:
        return FileResponse(PAGE)

    @app.post("/api/ask")
    def ask(body: Question) -> dict:
        return agent.ask(body.question).to_dict()

    return app
