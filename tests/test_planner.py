import json
from unittest.mock import MagicMock, patch
from tohtml.agents.planner import run_planner

SAMPLE_ANALYSIS = {
    "input_type": "json",
    "fields": [
        {"name": "month", "type": "categorical", "sample_values": ["Jan", "Feb"]},
        {"name": "sales", "type": "numeric", "sample_values": [1200, 1500]},
    ],
    "data_summary": "月度销售数据",
    "chart_recommendations": [
        {
            "chart_type": "bar",
            "title": "月度销售额",
            "description": "柱状图",
            "x_field": "month",
            "y_field": "sales",
            "tags": ["bar", "category"],
            "layout": "full",
        }
    ],
}

SAMPLE_TASKS = [
    {
        "task_id": "chart_001",
        "chart_type": "bar",
        "title": "月度销售额",
        "description": "类目x轴(month), 数值y轴(sales)",
        "data_slice": {"x": ["Jan", "Feb"], "y": [1200, 1500]},
        "tags": ["bar", "category"],
        "layout": "full",
    }
]


def _make_mock_llm(content: str):
    mock_response = MagicMock()
    mock_response.content = content
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = mock_response
    return mock_llm


def test_run_planner_returns_tasks():
    with patch("tohtml.agents.planner.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm(json.dumps(SAMPLE_TASKS))
        state = {
            "raw_input": '[{"month":"Jan","sales":1200},{"month":"Feb","sales":1500}]',
            "analysis": SAMPLE_ANALYSIS,
        }
        result = run_planner(state)

    assert "tasks" in result
    assert len(result["tasks"]) == 1
    task = result["tasks"][0]
    assert task["task_id"] == "chart_001"
    assert task["chart_type"] == "bar"
    assert "data_slice" in task
    assert "tags" in task
    assert "layout" in task


def test_run_planner_strips_markdown():
    wrapped = "```json\n" + json.dumps(SAMPLE_TASKS) + "\n```"
    with patch("tohtml.agents.planner.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm(wrapped)
        state = {"raw_input": "data", "analysis": SAMPLE_ANALYSIS}
        result = run_planner(state)

    assert len(result["tasks"]) == 1


def test_run_planner_fallback_on_empty_tasks():
    with patch("tohtml.agents.planner.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm("[]")
        state = {"raw_input": "some text", "analysis": SAMPLE_ANALYSIS}
        result = run_planner(state)

    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["chart_type"] == "table"


def test_run_planner_raises_on_invalid_json():
    with patch("tohtml.agents.planner.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm("not valid json")
        state = {"raw_input": "data", "analysis": SAMPLE_ANALYSIS}
        import pytest
        with pytest.raises(ValueError, match="Planner: LLM returned invalid JSON"):
            run_planner(state)
