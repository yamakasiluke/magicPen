import subprocess
from pathlib import Path

from langchain_core.tools import tool
from langgraph.types import interrupt


@tool
def run_shell(
    command: str,
    cwd: str,
    timeout_seconds: int = 60,
    require_approval: bool = True,
) -> str:
    """Run a shell command after optional human approval."""
    working_directory = Path(cwd).expanduser().resolve()
    if not working_directory.exists() or not working_directory.is_dir():
        raise ValueError(f"Working directory does not exist: {cwd}")

    if require_approval:
        decision = interrupt(
            {
                "kind": "approval",
                "action": "run_shell",
                "cwd": str(working_directory),
                "command": command,
                "message": "Approve running this shell command?",
            }
        )
        approved = decision.get("approved", False) if isinstance(decision, dict) else bool(decision)
        if not approved:
            return "Shell command cancelled by user."

    completed = subprocess.run(
        command,
        cwd=working_directory,
        shell=True,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )
    output = "\n".join(part for part in [completed.stdout, completed.stderr] if part)
    return f"exit_code={completed.returncode}\n{output[:12000]}"
