import json
from typing import Literal

from langchain_core.messages import AIMessage, ToolMessage

from magicpen.graph.state import AgentState


def create_inspection_request(state: AgentState) -> dict:
    return {
        "messages": [
            AIMessage(
                content="Inspecting repository structure before planning.",
                tool_calls=[
                    {
                        "name": "list_files",
                        "args": {"root": state["repo_root"], "glob": "**/*", "limit": 80},
                        "id": "inspect_repo",
                    }
                ],
            )
        ],
        "execution_log": ["Queued repository inspection."],
    }


def synthesize_plan(state: AgentState) -> dict:
    file_inventory = _latest_file_inventory(state.get("messages", []))
    file_count = len(file_inventory)
    task = state.get("task", "")
    plan = [
        f"Restate the requested change and confirm the target repository: {task}",
        "Inspect the repository structure before choosing edit points "
        f"({file_count} visible files found).",
        "Identify the smallest set of files and tests needed for the change.",
        "Apply changes through approval-gated edit tools.",
        "Run focused verification and summarize the outcome.",
    ]
    if file_inventory:
        preview = ", ".join(file_inventory[:5])
        plan.insert(2, f"Use these initial files as context: {preview}")
    return {
        "plan": plan,
        "status": "planned",
        "execution_log": ["Synthesized implementation plan."],
    }


def route_after_plan(state: AgentState) -> Literal["approval", "finalize"]:
    return "approval" if state.get("mode") == "run" else "finalize"


def _latest_file_inventory(messages: list) -> list[str]:
    for message in reversed(messages):
        if not isinstance(message, ToolMessage):
            continue
        try:
            payload = json.loads(str(message.content))
        except json.JSONDecodeError:
            continue
        files = payload.get("files")
        if isinstance(files, list):
            return [str(path) for path in files]
    return []
