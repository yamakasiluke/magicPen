from pathlib import Path

from magicpen.application import AgentService
from magicpen.application.models import AgentMode, AgentRequest, ApprovalRequest, RunStatus
from magicpen.config import Settings


def test_plan_completes_with_repository_inspection(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "example.py").write_text("print('hello')\n", encoding="utf-8")
    service = AgentService(settings=_settings(tmp_path))

    result = service.start(
        AgentRequest(prompt="Explain the implementation shape", repo_root=repo, mode=AgentMode.plan)
    )

    assert result.status == RunStatus.completed
    assert result.interrupts == []
    assert result.plan
    assert any("example.py" in step for step in result.plan)


def test_run_interrupts_and_can_be_rejected(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    service = AgentService(settings=_settings(tmp_path))

    interrupted = service.start(
        AgentRequest(prompt="Implement a tiny feature", repo_root=repo, mode=AgentMode.run)
    )

    assert interrupted.status == RunStatus.interrupted
    assert interrupted.interrupts

    rejected = service.approve(interrupted.thread_id, ApprovalRequest(approved=False))

    assert rejected.status == RunStatus.cancelled
    assert "cancelled" in rejected.summary.lower()


def _settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "data"
    return Settings(
        storage={
            "data_dir": data_dir,
            "checkpoint_db": data_dir / "checkpoints.sqlite",
            "metadata_db": data_dir / "runs.sqlite",
        }
    )
