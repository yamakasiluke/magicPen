import json
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from magicpen.application import AgentService
from magicpen.application.models import (
    AgentMode,
    AgentRequest,
    ApprovalRequest,
    ResumeRequest,
    RunResult,
)
from magicpen.config import Settings

app = typer.Typer(no_args_is_help=True, help="MagicPen code agent.")
console = Console()
DEFAULT_REPO = Path(".")


@app.command()
def plan(
    prompt: Annotated[str, typer.Argument(help="Task or question for the agent.")],
    repo: Annotated[Path, typer.Option("--repo", "-C", help="Repository root.")] = DEFAULT_REPO,
    thread_id: Annotated[str | None, typer.Option("--thread-id", help="Reuse a thread ID.")] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON output.")] = False,
) -> None:
    service = AgentService()
    result = service.start(
        AgentRequest(prompt=prompt, repo_root=repo, mode=AgentMode.plan, thread_id=thread_id)
    )
    _render_result(result, json_output=json_output)


@app.command()
def run(
    prompt: Annotated[str, typer.Argument(help="Implementation request for the agent.")],
    repo: Annotated[Path, typer.Option("--repo", "-C", help="Repository root.")] = DEFAULT_REPO,
    thread_id: Annotated[str | None, typer.Option("--thread-id", help="Reuse a thread ID.")] = None,
    auto_approve: Annotated[
        bool, typer.Option("--auto-approve", help="Approve the first interrupt.")
    ] = False,
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON output.")] = False,
) -> None:
    service = AgentService()
    result = service.start(
        AgentRequest(prompt=prompt, repo_root=repo, mode=AgentMode.run, thread_id=thread_id)
    )
    if auto_approve and result.interrupts:
        result = service.approve(result.thread_id, ApprovalRequest(approved=True))
    _render_result(result, json_output=json_output)


@app.command()
def resume(
    thread_id: Annotated[str, typer.Argument(help="Thread ID to resume.")],
    resume_value: Annotated[
        str, typer.Option("--resume-value", help="JSON resume payload.")
    ] = "true",
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON output.")] = False,
) -> None:
    service = AgentService()
    result = service.resume(thread_id, ResumeRequest(value=_parse_resume_value(resume_value)))
    _render_result(result, json_output=json_output)


@app.command()
def approve(
    thread_id: Annotated[str, typer.Argument(help="Thread ID to approve.")],
    reject: Annotated[bool, typer.Option("--reject", help="Reject instead of approve.")] = False,
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON output.")] = False,
) -> None:
    service = AgentService()
    result = service.approve(thread_id, ApprovalRequest(approved=not reject))
    _render_result(result, json_output=json_output)


@app.command()
def history(
    limit: Annotated[int, typer.Option("--limit", help="Number of runs to show.")] = 20,
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON output.")] = False,
) -> None:
    service = AgentService()
    runs = service.history(limit=limit)
    if json_output:
        console.print(json.dumps([run.model_dump(mode="json") for run in runs], indent=2))
        return
    table = Table(title="MagicPen Runs")
    table.add_column("Thread")
    table.add_column("Status")
    table.add_column("Mode")
    table.add_column("Prompt")
    for run_summary in runs:
        table.add_row(
            run_summary.thread_id,
            run_summary.status.value,
            run_summary.mode.value,
            run_summary.prompt[:80],
        )
    console.print(table)


@app.command("config")
def show_config(
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON output.")] = False,
) -> None:
    settings = Settings()
    if json_output:
        console.print(json.dumps(settings.safe_dump(), indent=2))
        return
    console.print(Panel(json.dumps(settings.safe_dump(), indent=2), title="MagicPen Config"))


@app.command()
def serve(
    host: Annotated[str, typer.Option("--host", help="Bind host.")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", help="Bind port.")] = 8010,
) -> None:
    import uvicorn

    uvicorn.run("magicpen.api.app:create_app", host=host, port=port, factory=True)


def _render_result(result: RunResult, *, json_output: bool) -> None:
    if json_output:
        console.print(result.model_dump_json(indent=2))
        return

    console.print(
        Panel(
            result.summary or "Awaiting next step.",
            title=f"{result.status.value} | {result.thread_id}",
        )
    )
    if result.plan:
        table = Table(title="Plan")
        table.add_column("#", justify="right")
        table.add_column("Step")
        for index, step in enumerate(result.plan, 1):
            table.add_row(str(index), step)
        console.print(table)
    if result.execution_log:
        console.print(Panel("\n".join(result.execution_log), title="Execution Log"))
    if result.interrupts:
        interrupt_payload = json.dumps(
            [interrupt.model_dump(mode="json") for interrupt in result.interrupts],
            indent=2,
        )
        console.print(Panel(interrupt_payload, title="Interrupts"))
        console.print(f"Resume with: magicpen approve {result.thread_id}")


def _parse_resume_value(value: str) -> Any:
    lowered = value.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def main() -> None:
    app()
