from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class AgentMode(StrEnum):
    plan = "plan"
    run = "run"


class RunStatus(StrEnum):
    running = "running"
    completed = "completed"
    interrupted = "interrupted"
    cancelled = "cancelled"
    failed = "failed"


class AgentRequest(BaseModel):
    prompt: str = Field(min_length=1)
    repo_root: Path = Field(default_factory=Path.cwd)
    mode: AgentMode = AgentMode.plan
    thread_id: str | None = None


class InterruptInfo(BaseModel):
    id: str | None = None
    value: Any


class RunResult(BaseModel):
    thread_id: str
    status: RunStatus
    mode: AgentMode
    prompt: str
    repo_root: Path
    summary: str = ""
    plan: list[str] = Field(default_factory=list)
    execution_log: list[str] = Field(default_factory=list)
    interrupts: list[InterruptInfo] = Field(default_factory=list)


class ResumeRequest(BaseModel):
    value: Any


class ApprovalRequest(BaseModel):
    approved: bool = True
    edits: dict[str, Any] = Field(default_factory=dict)


class RunSummary(BaseModel):
    thread_id: str
    status: RunStatus
    mode: AgentMode
    prompt: str
    repo_root: Path
    summary: str = ""
    created_at: datetime
    updated_at: datetime
