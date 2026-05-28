import json
from unittest.mock import MagicMock, patch
from tohtml.graph import run_pipeline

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

SNIPPET = '<div id="chart_001" style="width:100%;height:400px;"></div><script>const chart_001 = echarts.init(document.getElementById("chart_001")); chart_001.setOption({});</script>'


def _mock_llm(content: str):
    resp = MagicMock()
    resp.content = content
    llm = MagicMock()
    llm.invoke.return_value = resp
    return llm


def test_pipeline_returns_final_html(tmp_library):
    with patch("tohtml.agents.analyzer.ChatOpenAI") as MockA, \
         patch("tohtml.agents.planner.ChatOpenAI") as MockP, \
         patch("tohtml.agents.component_agent.ChatOpenAI") as MockC, \
         patch("tohtml.agents.component_agent._library", tmp_library):

        MockA.return_value = _mock_llm(ANALYSIS_JSON)
        MockP.return_value = _mock_llm(TASKS_JSON)
        MockC.return_value = _mock_llm(SNIPPET)

        result = run_pipeline('[{"month": "Jan", "sales": 1200}]')

    assert "final_html" in result
    html = result["final_html"]
    assert "<!DOCTYPE html>" in html
    assert "echarts" in html.lower()
    assert "月度数据" in html


def test_pipeline_tracks_component_creation(tmp_library):
    with patch("tohtml.agents.analyzer.ChatOpenAI") as MockA, \
         patch("tohtml.agents.planner.ChatOpenAI") as MockP, \
         patch("tohtml.agents.component_agent.ChatOpenAI") as MockC, \
         patch("tohtml.agents.component_agent._library", tmp_library):

        MockA.return_value = _mock_llm(ANALYSIS_JSON)
        MockP.return_value = _mock_llm(TASKS_JSON)
        MockC.return_value = _mock_llm(SNIPPET)

        result = run_pipeline('[{"month": "Jan", "sales": 1200}]')

    assert len(result["components_created"]) >= 1
