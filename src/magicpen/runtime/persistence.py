from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from langgraph.checkpoint.memory import InMemorySaver
from sqlmodel import Field, Session, SQLModel, create_engine, select

from magicpen.application.models import AgentMode, RunStatus, RunSummary
from magicpen.config import Settings


class RunRecord(SQLModel, table=True):
    thread_id: str = Field(primary_key=True)
    status: str
    mode: str
    prompt: str
    repo_root: str
    summary: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def to_summary(self) -> RunSummary:
        return RunSummary(
            thread_id=self.thread_id,
            status=RunStatus(self.status),
            mode=AgentMode(self.mode),
            prompt=self.prompt,
            repo_root=Path(self.repo_root),
            summary=self.summary,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )


class RunMetadataStore:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        if str(database_path) != ":memory:":
            database_path.parent.mkdir(parents=True, exist_ok=True)
            uri = f"sqlite:///{database_path}"
        else:
            uri = "sqlite:///:memory:"
        self.engine = create_engine(uri)
        SQLModel.metadata.create_all(self.engine)

    def upsert(
        self,
        *,
        thread_id: str,
        prompt: str,
        repo_root: Path,
        mode: AgentMode,
        status: RunStatus,
        summary: str,
    ) -> RunRecord:
        with Session(self.engine) as session:
            record = session.get(RunRecord, thread_id)
            now = datetime.now(UTC)
            if record is None:
                record = RunRecord(
                    thread_id=thread_id,
                    prompt=prompt,
                    repo_root=str(repo_root),
                    mode=mode.value,
                    status=status.value,
                    summary=summary,
                    created_at=now,
                    updated_at=now,
                )
            else:
                record.prompt = prompt
                record.repo_root = str(repo_root)
                record.mode = mode.value
                record.status = status.value
                record.summary = summary
                record.updated_at = now
            session.add(record)
            session.commit()
            session.refresh(record)
            return record

    def get(self, thread_id: str) -> RunRecord | None:
        with Session(self.engine) as session:
            return session.get(RunRecord, thread_id)

    def list(self, limit: int = 20) -> list[RunRecord]:
        statement = select(RunRecord).order_by(RunRecord.updated_at.desc()).limit(limit)
        with Session(self.engine) as session:
            return list(session.exec(statement).all())


@contextmanager
def checkpointer_for(settings: Settings) -> Iterator[object]:
    if settings.storage.checkpointer == "memory":
        yield InMemorySaver()
        return

    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
    except ImportError as error:
        message = "Install langgraph-checkpoint-sqlite to use SQLite checkpoints."
        raise RuntimeError(message) from error

    checkpoint_path = str(settings.storage.checkpoint_db)
    with SqliteSaver.from_conn_string(checkpoint_path) as checkpointer:
        yield checkpointer
