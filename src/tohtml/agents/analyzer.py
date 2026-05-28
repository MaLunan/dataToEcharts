import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import OPENAI_BASE_URL, OPENAI_MODEL
from ..state import PipelineState

_SYSTEM_PROMPT = """\
You are a data analyst. Given raw data (text or JSON), analyze it and respond with valid JSON only.

Response structure (no markdown, no extra text):
{
  "input_type": "json" | "text",
  "fields": [{"name": "...", "type": "numeric|categorical|temporal|text", "sample_values": [...]}],
  "data_summary": "one-sentence description",
  "chart_recommendations": [
    {
      "chart_type": "bar|line|pie|scatter|heatmap",
      "title": "...",
      "description": "...",
      "x_field": "...",
      "y_field": "...",
      "tags": ["..."],
      "layout": "full" | "half"
    }
  ]
}"""


def run_analyzer(state: PipelineState) -> dict:
    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0, base_url=OPENAI_BASE_URL)
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=f"Analyze this data:\n\n{state['raw_input']}"),
    ]
    response = llm.invoke(messages)
    content = response.content.strip()

    # Strip markdown code fences if present
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0].strip()

    try:
        analysis = json.loads(content)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Analyzer: LLM returned invalid JSON. Parse error: {e}\nRaw content:\n{content[:500]}"
        ) from e
    return {
        "input_type": analysis.get("input_type", "text"),
        "analysis": analysis,
    }
