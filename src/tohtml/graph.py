from langgraph.graph import StateGraph, END
from langgraph.types import Send

from .state import PipelineState
from .agents.analyzer import run_analyzer
from .agents.planner import run_planner
from .agents.component_agent import run_component_agent
from .agents.assembler import run_assembler


def _analyzer_node(state: PipelineState) -> dict:
    print("[1/4] 分析数据中...")
    return run_analyzer(state)


def _planner_node(state: PipelineState) -> dict:
    print("[2/4] 规划图表任务...")
    return run_planner(state)


def _route_to_components(state: PipelineState) -> list[Send]:
    """Fanout: send each task to a separate component_agent node invocation."""
    print(f"[3/4] 生成组件（共 {len(state['tasks'])} 个）...")
    return [Send("component_agent", task) for task in state["tasks"]]


def _component_agent_node(task: dict) -> dict:
    chart_type = task.get("chart_type", "?")
    task_id = task.get("task_id", "?")
    snippet, action, comp_id, issues = run_component_agent(task)
    if issues:
        print(f"      [{action}] {task_id} ({chart_type}) ⚠ {issues[0]}")
    else:
        print(f"      [{action}] {task_id} ({chart_type}) ✓")
    result: dict = {"components": [snippet]}
    if action == "reused":
        result["components_used"] = [comp_id]
    else:
        result["components_created"] = [comp_id]
    return result


def _assembler_node(state: PipelineState) -> dict:
    print("[4/4] 组装 HTML...")
    return run_assembler(state)


def _build_graph():
    builder = StateGraph(PipelineState)

    builder.add_node("analyzer", _analyzer_node)
    builder.add_node("planner", _planner_node)
    builder.add_node("component_agent", _component_agent_node)
    builder.add_node("assembler", _assembler_node)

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
