from typing import Literal

from langgraph.types import interrupt

from magicpen.graph.state import AgentState


def approval_node(state: AgentState) -> dict:
    decision = interrupt(
        {
            "kind": "approval",
            "action": "execute_plan",
            "task": state.get("task", ""),
            "repo_root": state.get("repo_root", ""),
            "plan": state.get("plan", []),
            "message": "Approve entering the implementation phase?",
        }
    )
    approved = decision.get("approved", False) if isinstance(decision, dict) else bool(decision)
    status = "approved" if approved else "cancelled"
    return {
        "approval": {"approved": approved, "raw": decision},
        "status": status,
        "execution_log": ["Implementation approved." if approved else "Implementation rejected."],
    }


def route_after_approval(state: AgentState) -> Literal["execute", "finalize"]:
    return "execute" if state.get("approval", {}).get("approved") else "finalize"


def execute_node(state: AgentState) -> dict:
    return {
        "status": "completed",
        "execution_log": [
            "Approval received; side-effecting edit and shell tools are available "
            "for the next agent loop."
        ],
    }


def finalize_node(state: AgentState) -> dict:
    status = state.get("status") or "completed"
    if status == "cancelled":
        summary = "Run cancelled before side effects."
    elif state.get("mode") == "plan":
        summary = "Plan ready. No side effects were performed."
        status = "completed"
    else:
        summary = "Run completed through the current implementation slice."
    return {"status": status, "final_summary": summary}
