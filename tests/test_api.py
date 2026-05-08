from pathlib import Path

from fastapi.testclient import TestClient

from magicpen.api import create_app
from magicpen.config import Settings


def test_api_starts_plan_run(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    client = TestClient(create_app(settings=_settings(tmp_path)))

    response = client.post(
        "/runs",
        json={"prompt": "Inspect API flow", "repo_root": str(repo), "mode": "plan"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["mode"] == "plan"


def _settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "data"
    return Settings(
        storage={
            "data_dir": data_dir,
            "checkpoint_db": data_dir / "checkpoints.sqlite",
            "metadata_db": data_dir / "runs.sqlite",
        }
    )
