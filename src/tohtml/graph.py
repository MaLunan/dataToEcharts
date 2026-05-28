import asyncio

from .state import PipelineState
from .agents.analyzer import run_analyzer
from .agents.planner import run_planner
from .agents.component_agent import run_component_agent
from .agents.assembler import run_assembler
from .llm import LLMCallable, OpenAILLM


async def _run_async(raw_input: str, llm: LLMCallable) -> PipelineState:
    state: PipelineState = {
        "raw_input": raw_input,
        "input_type": "",
        "analysis": {},
        "tasks": [],
        "components": [],
        "components_used": [],
        "components_created": [],
        "final_html": "",
    }

    print("[1/4] 分析数据中...")
    state.update(await run_analyzer(state, llm))

    print("[2/4] 规划图表任务...")
    state.update(await run_planner(state, llm))

    print(f"[3/4] 生成组件（共 {len(state['tasks'])} 个）...")

    async def process_task(task: dict) -> tuple[str, str, str, list]:
        chart_type = task.get("chart_type", "?")
        task_id = task.get("task_id", "?")
        snippet, action, comp_id, issues = await run_component_agent(task, llm)
        if issues:
            print(f"      [{action}] {task_id} ({chart_type}) ⚠ {issues[0]}")
        else:
            print(f"      [{action}] {task_id} ({chart_type}) ✓")
        return snippet, action, comp_id, issues

    results = await asyncio.gather(*[process_task(t) for t in state["tasks"]])

    for snippet, action, comp_id, _issues in results:
        state["components"].append(snippet)
        if action == "reused":
            state["components_used"].append(comp_id)
        else:
            state["components_created"].append(comp_id)

    print("[4/4] 组装 HTML...")
    state.update(run_assembler(state))

    return state


async def run_pipeline_async(raw_input: str, llm: LLMCallable | None = None) -> PipelineState:
    """Async pipeline — pass a custom LLM or use the default OpenAI backend."""
    if llm is None:
        llm = OpenAILLM()
    return await _run_async(raw_input, llm)


def run_pipeline(raw_input: str, llm: LLMCallable | None = None) -> PipelineState:
    """Sync wrapper for CLI use."""
    if llm is None:
        llm = OpenAILLM()
    return asyncio.run(_run_async(raw_input, llm))
