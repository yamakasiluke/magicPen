from pathlib import Path
from uuid import uuid4

from langgraph.types import Command

from magicpen.application.models import (
    AgentMode,
    AgentRequest,
    ApprovalRequest,
    InterruptInfo,
    ResumeRequest,
    RunResult,
    RunStatus,
    RunSummary,
)
from magicpen.config import Settings
from magicpen.graph.builder import build_agent_graph
from magicpen.runtime.persistence import RunMetadataStore, checkpointer_for


class AgentService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self.settings.ensure_storage_dirs()
        self.metadata = RunMetadataStore(self.settings.storage.metadata_db)

    def start(self, request: AgentRequest) -> RunResult:
        thread_id = request.thread_id or str(uuid4())
        repo_root = request.repo_root.expanduser().resolve()
        self.metadata.upsert(
            thread_id=thread_id,
            prompt=request.prompt,
            repo_root=repo_root,
            mode=request.mode,
            status=RunStatus.running,
            summary="Run started.",
        )
        payload = {
            "task": request.prompt,
            "repo_root": str(repo_root),
            "mode": request.mode.value,
            "messages": [],
            "execution_log": [],
        }
        try:
            result = self._invoke(payload, thread_id)
        except Exception as error:
            self.metadata.upsert(
                thread_id=thread_id,
                prompt=request.prompt,
                repo_root=repo_root,
                mode=request.mode,
                status=RunStatus.failed,
                summary=str(error),
            )
            raise
        return self._record_result(thread_id, request.prompt, repo_root, request.mode, result)

    def resume(self, thread_id: str, request: ResumeRequest) -> RunResult:
        record = self.metadata.get(thread_id)
        result = self._invoke(Command(resume=request.value), thread_id)
        prompt = record.prompt if record else ""
        repo_root = Path(record.repo_root) if record else Path.cwd()
        mode = AgentMode(record.mode) if record else AgentMode.run
        return self._record_result(thread_id, prompt, repo_root, mode, result)

    def approve(self, thread_id: str, request: ApprovalRequest) -> RunResult:
        return self.resume(
            thread_id,
            ResumeRequest(value={"approved": request.approved, "edits": request.edits}),
        )

    def history(self, limit: int = 20) -> list[RunSummary]:
        return [record.to_summary() for record in self.metadata.list(limit=limit)]

    def _invoke(self, payload: dict | Command, thread_id: str) -> dict:
        config = {"configurable": {"thread_id": thread_id}}
        with checkpointer_for(self.settings) as checkpointer:
            graph = build_agent_graph(checkpointer=checkpointer)
            return graph.invoke(payload, config=config)

    def _record_result(
        self,
        thread_id: str,
        prompt: str,
        repo_root: Path,
        mode: AgentMode,
        result: dict,
    ) -> RunResult:
        interrupts = self._extract_interrupts(result)
        status = RunStatus.interrupted if interrupts else self._coerce_status(result.get("status"))
        summary = result.get("final_summary") or result.get("summary") or ""
        plan = list(result.get("plan") or [])
        execution_log = list(result.get("execution_log") or [])
        self.metadata.upsert(
            thread_id=thread_id,
            prompt=prompt,
            repo_root=repo_root,
            mode=mode,
            status=status,
            summary=summary or ("Awaiting approval." if interrupts else "Run completed."),
        )
        return RunResult(
            thread_id=thread_id,
            status=status,
            mode=mode,
            prompt=prompt,
            repo_root=repo_root,
            summary=summary,
            plan=plan,
            execution_log=execution_log,
            interrupts=interrupts,
        )

    @staticmethod
    def _extract_interrupts(result: dict) -> list[InterruptInfo]:
        raw_interrupts = result.get("__interrupt__") or []
        extracted: list[InterruptInfo] = []
        for interrupt in raw_interrupts:
            extracted.append(
                InterruptInfo(
                    id=getattr(interrupt, "id", None),
                    value=getattr(interrupt, "value", interrupt),
                )
            )
        return extracted

    @staticmethod
    def _coerce_status(value: object) -> RunStatus:
        if isinstance(value, RunStatus):
            return value
        try:
            return RunStatus(str(value or RunStatus.completed.value))
        except ValueError:
            return RunStatus.completed
