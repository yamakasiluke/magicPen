from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from magicpen.graph.nodes.executor import (
    approval_node,
    execute_node,
    finalize_node,
    route_after_approval,
)
from magicpen.graph.nodes.planner import (
    create_inspection_request,
    route_after_plan,
    synthesize_plan,
)
from magicpen.graph.state import AgentState
from magicpen.tools.repo import read_only_tools


def build_agent_graph(checkpointer: object):
    builder = StateGraph(AgentState)
    builder.add_node("inspect_request", create_inspection_request)
    builder.add_node("tools", ToolNode(read_only_tools()))
    builder.add_node("synthesize_plan", synthesize_plan)
    builder.add_node("approval", approval_node)
    builder.add_node("execute", execute_node)
    builder.add_node("finalize", finalize_node)

    builder.add_edge(START, "inspect_request")
    builder.add_edge("inspect_request", "tools")
    builder.add_edge("tools", "synthesize_plan")
    builder.add_conditional_edges("synthesize_plan", route_after_plan)
    builder.add_conditional_edges("approval", route_after_approval)
    builder.add_edge("execute", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile(checkpointer=checkpointer)
