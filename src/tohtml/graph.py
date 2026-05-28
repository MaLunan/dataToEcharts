from langgraph.graph import StateGraph, END
from langgraph.types import Send

from .state import PipelineState
from .agents.analyzer import run_analyzer
from .agents.planner import run_planner
from .agents.component_agent import run_component_agent
from .agents.assembler import run_assembler


def _planner_node(state: PipelineState) -> dict:
    return run_planner(state)


def _route_to_components(state: PipelineState) -> list[Send]:
    """Fanout: send each task to a separate component_agent node invocation."""
    return [Send("component_agent", task) for task in state["tasks"]]


def _component_agent_node(task: dict) -> dict:
    snippet, action, comp_id = run_component_agent(task)
    result: dict = {"components": [snippet]}
    if action == "reused":
        result["components_used"] = [comp_id]
    else:
        result["components_created"] = [comp_id]
    return result


def _build_graph():
    builder = StateGraph(PipelineState)

    builder.add_node("analyzer", run_analyzer)
    builder.add_node("planner", _planner_node)
    builder.add_node("component_agent", _component_agent_node)
    builder.add_node("assembler", run_assembler)

    builder.set_entry_point("analyzer")
    builder.add_edge("analyzer", "planner")
    builder.add_conditional_edges("planner", _route_to_components, ["component_agent"])
    builder.add_edge("component_agent", "assembler")
    builder.add_edge("assembler", END)

    return builder.compile()


_pipeline = _build_graph()


def run_pipeline(raw_input: str) -> PipelineState:
    """Run the full pipeline and return the final state."""
    initial: PipelineState = {
        "raw_input": raw_input,
        "input_type": "",
        "analysis": {},
        "tasks": [],
        "components": [],
        "components_used": [],
        "components_created": [],
        "final_html": "",
    }
    return _pipeline.invoke(initial)
