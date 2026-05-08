import operator
from typing import Annotated, Any, Literal

from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages
from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    task: str
    repo_root: str
    mode: Literal["plan", "run"]
    messages: Annotated[list[AnyMessage], add_messages]
    plan: list[str]
    status: str
    final_summary: str
    approval: dict[str, Any]
    execution_log: Annotated[list[str], operator.add]
