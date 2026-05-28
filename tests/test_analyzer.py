import json
import pytest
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


def _make_async_llm(response_content: str):
    async def llm(messages, *, system=None):
        return response_content
    return llm


async def test_run_analyzer_json_input():
    state = {"raw_input": '[{"month": "Jan", "sales": 1200}]', "input_type": ""}
    result = await run_analyzer(state, _make_async_llm(json.dumps(SAMPLE_ANALYSIS)))

    assert result["input_type"] == "json"
    assert result["analysis"]["data_summary"] == "月度销售数据，2条记录"
    assert len(result["analysis"]["chart_recommendations"]) == 1
    assert result["analysis"]["chart_recommendations"][0]["chart_type"] == "bar"


async def test_run_analyzer_strips_markdown_code_block():
    wrapped = "```json\n" + json.dumps(SAMPLE_ANALYSIS) + "\n```"
    state = {"raw_input": "some data", "input_type": ""}
    result = await run_analyzer(state, _make_async_llm(wrapped))

    assert result["input_type"] == "json"


async def test_run_analyzer_text_input():
    text_analysis = {**SAMPLE_ANALYSIS, "input_type": "text"}
    state = {"raw_input": "month,sales\nJan,1200", "input_type": ""}
    result = await run_analyzer(state, _make_async_llm(json.dumps(text_analysis)))

    assert result["input_type"] == "text"


async def test_run_analyzer_raises_on_invalid_json():
    state = {"raw_input": "data", "input_type": ""}
    with pytest.raises(ValueError, match="Analyzer: LLM returned invalid JSON"):
        await run_analyzer(state, _make_async_llm("this is not json at all"))
