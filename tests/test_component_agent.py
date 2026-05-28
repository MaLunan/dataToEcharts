import json
from unittest.mock import MagicMock, patch
import pytest
from tohtml.agents.component_agent import run_component_agent

TASK = {
    "task_id": "chart_001",
    "chart_type": "bar",
    "title": "月度销售额",
    "description": "bar chart with month x-axis",
    "data_slice": {"x": ["Jan", "Feb"], "y": [1200, 1500]},
    "tags": ["bar", "category"],
    "layout": "full",
}

EXISTING_SNIPPET = (
    '<div id="chart_000" style="width:100%;height:400px;"></div>\n'
    "<script>\n"
    "  const chart_000 = echarts.init(document.getElementById('chart_000'));\n"
    "  chart_000.setOption({xAxis:{data:['A']},yAxis:{},series:[{type:'bar',data:[1]}]});\n"
    "</script>"
)

NEW_SNIPPET = (
    '<div id="chart_001" style="width:100%;height:400px;"></div>\n'
    "<script>\n"
    "  const chart_001 = echarts.init(document.getElementById('chart_001'));\n"
    "  chart_001.setOption({xAxis:{data:['Jan','Feb']},yAxis:{},series:[{type:'bar',data:[1200,1500]}]});\n"
    "</script>"
)


def _make_mock_llm(content: str):
    mock_response = MagicMock()
    mock_response.content = content
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = mock_response
    return mock_llm


def test_exact_match_reuses_component(tmp_library):
    meta = {
        "description": "basic bar",
        "chart_type": "bar",
        "tags": ["bar", "category"],
        "created_at": "2026-05-28",
    }
    tmp_library.save_component("echarts_bar_basic", EXISTING_SNIPPET, meta)

    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(NEW_SNIPPET)
            snippet, action, comp_id = run_component_agent(TASK, library=tmp_library)

    assert action == "reused"
    assert "chart_001" in snippet  # id replaced
    assert MockLLM.return_value.invoke.call_count == 0  # no LLM call needed


def test_similar_match_derives_component(tmp_library):
    meta = {
        "description": "basic bar",
        "chart_type": "bar",
        "tags": ["bar"],        # only partial tag overlap
        "created_at": "2026-05-28",
    }
    tmp_library.save_component("echarts_bar_basic", EXISTING_SNIPPET, meta)

    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(NEW_SNIPPET)
            snippet, action, comp_id = run_component_agent(TASK, library=tmp_library)

    assert action == "derived"
    assert snippet == NEW_SNIPPET
    assert MockLLM.return_value.invoke.call_count == 1  # LLM adapts existing


def test_no_match_generates_from_scratch(tmp_library):
    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(NEW_SNIPPET)
            snippet, action, comp_id = run_component_agent(TASK, library=tmp_library)

    assert action == "generated"
    assert snippet == NEW_SNIPPET
    assert MockLLM.return_value.invoke.call_count == 1


def test_generated_component_saved_to_library(tmp_library):
    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(NEW_SNIPPET)
            snippet, action, comp_id = run_component_agent(TASK, library=tmp_library)

    assert len(tmp_library.list_components()) == 1
    saved = tmp_library.load_component(comp_id)
    assert saved == NEW_SNIPPET


def test_derived_component_has_parent_id(tmp_library):
    meta = {
        "description": "basic bar",
        "chart_type": "bar",
        "tags": ["bar"],
        "created_at": "2026-05-28",
    }
    tmp_library.save_component("echarts_bar_basic", EXISTING_SNIPPET, meta)

    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(NEW_SNIPPET)
            snippet, action, comp_id = run_component_agent(TASK, library=tmp_library)

    assert action == "derived"
    saved_meta = tmp_library.get_component_meta(comp_id)
    assert saved_meta["parent_id"] == "echarts_bar_basic"


def test_strips_markdown_from_llm_output(tmp_library):
    wrapped = "```html\n" + NEW_SNIPPET + "\n```"
    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(wrapped)
            snippet, action, comp_id = run_component_agent(TASK, library=tmp_library)

    assert snippet == NEW_SNIPPET
