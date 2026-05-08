from fastapi import FastAPI

from magicpen.application import AgentService
from magicpen.application.models import (
    AgentRequest,
    ApprovalRequest,
    ResumeRequest,
    RunResult,
    RunSummary,
)
from magicpen.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    service = AgentService(settings=settings)
    app = FastAPI(title="MagicPen", version="0.1.0")

    @app.post("/runs", response_model=RunResult)
    def start_run(request: AgentRequest) -> RunResult:
        return service.start(request)

    @app.post("/runs/{thread_id}/resume", response_model=RunResult)
    def resume_run(thread_id: str, request: ResumeRequest) -> RunResult:
        return service.resume(thread_id, request)

    @app.post("/runs/{thread_id}/approve", response_model=RunResult)
    def approve_run(thread_id: str, request: ApprovalRequest) -> RunResult:
        return service.approve(thread_id, request)

    @app.get("/runs", response_model=list[RunSummary])
    def list_runs(limit: int = 20) -> list[RunSummary]:
        return service.history(limit=limit)

    @app.get("/config")
    def get_config() -> dict:
        return service.settings.safe_dump()

    return app
