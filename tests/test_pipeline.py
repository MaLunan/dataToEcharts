import json
import pytest
from tohtml.graph import run_pipeline_async

ANALYSIS_JSON = json.dumps({
    "input_type": "json",
    "fields": [{"name": "month", "type": "categorical", "sample_values": ["Jan"]}],
    "data_summary": "月度数据",
    "chart_recommendations": [
        {"chart_type": "bar", "title": "Bar", "description": "bar chart",
         "x_field": "month", "y_field": "sales", "tags": ["bar"], "layout": "full"}
    ],
})

TASKS_JSON = json.dumps([{
    "task_id": "chart_001",
    "chart_type": "bar",
    "title": "月度销售",
    "description": "bar chart",
    "data_slice": {"x": ["Jan"], "y": [1200]},
    "tags": ["bar"],
    "layout": "full",
}])

SNIPPET = (
    '<div id="chart_001" style="width:100%;height:400px;"></div>'
    '<script>const chart_001 = echarts.init(document.getElementById("chart_001")); '
    'chart_001.setOption({});</script>'
)
VALID_REVIEW = '{"valid": true, "issues": [], "fixed_code": null}'


def _make_seq_llm(*responses: str):
    """Async LLM that returns each response in sequence."""
    it = iter(responses)

    async def llm(messages, *, system=None):
        return next(it)

    return llm


async def test_pipeline_returns_final_html(tmp_library):
    # sequence: analyzer → planner → component generate → component validate
    llm = _make_seq_llm(ANALYSIS_JSON, TASKS_JSON, SNIPPET, VALID_REVIEW)

    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "tohtml.agents.component_agent._library", tmp_library
    ):
        result = await run_pipeline_async('[{"month": "Jan", "sales": 1200}]', llm)

    assert "final_html" in result
    html = result["final_html"]
    assert "<!DOCTYPE html>" in html
    assert "echarts" in html.lower()
    assert "月度数据" in html


async def test_pipeline_tracks_component_creation(tmp_library):
    llm = _make_seq_llm(ANALYSIS_JSON, TASKS_JSON, SNIPPET, VALID_REVIEW)

    with __import__("unittest.mock", fromlist=["patch"]).patch(
        "tohtml.agents.component_agent._library", tmp_library
    ):
        result = await run_pipeline_async('[{"month": "Jan", "sales": 1200}]', llm)

    assert len(result["components_created"]) >= 1
