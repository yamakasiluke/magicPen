from pathlib import Path

from typer.testing import CliRunner

from magicpen.cli.app import app

runner = CliRunner()


def test_plan_command_outputs_json(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    env = _env(tmp_path)

    result = runner.invoke(
        app,
        ["plan", "Inspect the repo", "--repo", str(repo), "--json"],
        env=env,
    )

    assert result.exit_code == 0
    assert '"status": "completed"' in result.output
    assert '"mode": "plan"' in result.output


def _env(tmp_path: Path) -> dict[str, str]:
    data_dir = tmp_path / "data"
    return {
        "MAGICPEN_STORAGE__DATA_DIR": str(data_dir),
        "MAGICPEN_STORAGE__CHECKPOINT_DB": str(data_dir / "checkpoints.sqlite"),
        "MAGICPEN_STORAGE__METADATA_DB": str(data_dir / "runs.sqlite"),
    }
