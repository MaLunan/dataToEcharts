import json
from unittest.mock import MagicMock, patch
from tohtml.agents.analyzer import run_analyzer

SAMPLE_ANALYSIS = {
    "input_type": "json",
    "fields": [
        {"name": "month", "type": "categorical", "sample_values": ["Jan", "Feb"]},
        {"name": "sales", "type": "numeric", "sample_values": [1200, 1500]},
    ],
    "data_summary": "月度销售数据，2条记录",
    "chart_recommendations": [
        {
            "chart_type": "bar",
            "title": "月度销售额",
            "description": "类目x轴(month), 数值y轴(sales)",
            "x_field": "month",
            "y_field": "sales",
            "tags": ["bar", "category", "comparison"],
            "layout": "full",
        }
    ],
}


def _make_mock_llm(response_content: str):
    mock_response = MagicMock()
    mock_response.content = response_content
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = mock_response
    return mock_llm


def test_run_analyzer_json_input():
    with patch("tohtml.agents.analyzer.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm(json.dumps(SAMPLE_ANALYSIS))
        state = {"raw_input": '[{"month": "Jan", "sales": 1200}]', "input_type": ""}
        result = run_analyzer(state)

    assert result["input_type"] == "json"
    assert result["analysis"]["data_summary"] == "月度销售数据，2条记录"
    assert len(result["analysis"]["chart_recommendations"]) == 1
    assert result["analysis"]["chart_recommendations"][0]["chart_type"] == "bar"


def test_run_analyzer_strips_markdown_code_block():
    wrapped = "```json\n" + json.dumps(SAMPLE_ANALYSIS) + "\n```"
    with patch("tohtml.agents.analyzer.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm(wrapped)
        state = {"raw_input": "some data", "input_type": ""}
        result = run_analyzer(state)

    assert result["input_type"] == "json"


def test_run_analyzer_text_input():
    text_analysis = {**SAMPLE_ANALYSIS, "input_type": "text"}
    with patch("tohtml.agents.analyzer.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm(json.dumps(text_analysis))
        state = {"raw_input": "month,sales\nJan,1200", "input_type": ""}
        result = run_analyzer(state)

    assert result["input_type"] == "text"


def test_run_analyzer_raises_on_invalid_json():
    with patch("tohtml.agents.analyzer.ChatOpenAI") as MockLLM:
        MockLLM.return_value = _make_mock_llm("this is not json at all")
        state = {"raw_input": "data", "input_type": ""}
        import pytest
        with pytest.raises(ValueError, match="Analyzer: LLM returned invalid JSON"):
            run_analyzer(state)
