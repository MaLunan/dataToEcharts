import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import OPENAI_BASE_URL, OPENAI_MODEL
from ..state import PipelineState

_SYSTEM_PROMPT = """\
You are a data visualization planner. Given a data analysis result and raw data, produce a JSON array
of ComponentTask objects — one per chart. Slice the actual data values from the raw input.

Each task must follow this schema:
[
  {
    "task_id": "chart_001",
    "chart_type": "bar|line|pie|scatter|heatmap|table",
    "title": "...",
    "description": "axis mappings, tooltip config, any special requirements",
    "insight": "一句话总结该图表的核心发现或趋势，面向业务人员，语言简洁",
    "data_slice": {"x": [...], "y": [...]} (or relevant data structure),
    "tags": ["bar", "category", ...],
    "layout": "full" | "half"
  }
]

Respond with a JSON array only. No markdown, no extra text."""


def run_planner(state: PipelineState) -> dict:
    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0, base_url=OPENAI_BASE_URL)
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Analysis:\n{json.dumps(state['analysis'], ensure_ascii=False)}\n\n"
                f"Raw data:\n{state['raw_input']}"
            )
        ),
    ]
    response = llm.invoke(messages)
    content = response.content.strip()

    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0].strip()

    try:
        tasks = json.loads(content)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Planner: LLM returned invalid JSON. Parse error: {e}\nRaw content:\n{content[:500]}"
        ) from e

    if not tasks:
        tasks = [
            {
                "task_id": "chart_001",
                "chart_type": "table",
                "title": "数据概览",
                "description": "原始数据表格展示",
                "data_slice": {"raw": state["raw_input"]},
                "tags": ["table"],
                "layout": "full",
            }
        ]

    return {"tasks": tasks}
