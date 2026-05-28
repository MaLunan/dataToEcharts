from tohtml.agents.assembler import run_assembler

ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"

SNIPPET_A = '<div id="chart_001" style="width:100%;height:400px;"></div><script>const chart_001 = echarts.init(document.getElementById("chart_001")); chart_001.setOption({});</script>'
SNIPPET_B = '<div id="chart_002" style="width:100%;height:400px;"></div><script>const chart_002 = echarts.init(document.getElementById("chart_002")); chart_002.setOption({});</script>'


def test_assembler_returns_final_html():
    state = {
        "analysis": {"data_summary": "测试数据"},
        "tasks": [
            {"task_id": "chart_001", "title": "图表一", "layout": "full"},
            {"task_id": "chart_002", "title": "图表二", "layout": "half"},
        ],
        "components": [SNIPPET_A, SNIPPET_B],
    }
    result = run_assembler(state)
    assert "final_html" in result
    assert result["final_html"].startswith("<!DOCTYPE html>")


def test_echarts_cdn_loaded_before_snippets():
    state = {
        "analysis": {"data_summary": "data"},
        "tasks": [{"task_id": "chart_001", "title": "T", "layout": "full"}],
        "components": [SNIPPET_A],
    }
    html = run_assembler(state)["final_html"]
    cdn_pos = html.find(ECHARTS_CDN)
    snippet_pos = html.find("echarts.init")
    assert cdn_pos != -1, "ECharts CDN script tag must be present"
    assert cdn_pos < snippet_pos, "CDN script must appear before echarts.init() calls"


def test_full_layout_uses_col_full_class():
    state = {
        "analysis": {"data_summary": "data"},
        "tasks": [{"task_id": "chart_001", "title": "T", "layout": "full"}],
        "components": [SNIPPET_A],
    }
    html = run_assembler(state)["final_html"]
    assert 'class="col-full"' in html


def test_half_layout_uses_col_half_class():
    state = {
        "analysis": {"data_summary": "data"},
        "tasks": [{"task_id": "chart_002", "title": "T", "layout": "half"}],
        "components": [SNIPPET_B],
    }
    html = run_assembler(state)["final_html"]
    assert 'class="col-half"' in html


def test_page_title_from_data_summary():
    state = {
        "analysis": {"data_summary": "季度销售分析报告"},
        "tasks": [{"task_id": "chart_001", "title": "T", "layout": "full"}],
        "components": [SNIPPET_A],
    }
    html = run_assembler(state)["final_html"]
    assert "季度销售分析报告" in html


def test_both_snippets_present():
    state = {
        "analysis": {"data_summary": "data"},
        "tasks": [
            {"task_id": "chart_001", "title": "T1", "layout": "full"},
            {"task_id": "chart_002", "title": "T2", "layout": "half"},
        ],
        "components": [SNIPPET_A, SNIPPET_B],
    }
    html = run_assembler(state)["final_html"]
    assert "chart_001" in html
    assert "chart_002" in html


def test_generated_at_present():
    state = {
        "analysis": {"data_summary": "data"},
        "tasks": [{"task_id": "chart_001", "title": "T", "layout": "full"}],
        "components": [SNIPPET_A],
    }
    html = run_assembler(state)["final_html"]
    assert "Generated at" in html or "generated-at" in html
