import json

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


def _strip_markdown(content: str) -> str:
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0].strip()
    return content


async def run_analyzer(state: PipelineState, llm) -> dict:
    content = await llm(
        messages=[{"role": "user", "content": f"Analyze this data:\n\n{state['raw_input']}"}],
        system=_SYSTEM_PROMPT,
    )
    content = _strip_markdown(content)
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
