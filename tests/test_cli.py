from pathlib import Path
from unittest.mock import patch
from typer.testing import CliRunner
from tohtml.__main__ import app

runner = CliRunner()

PIPELINE_RESULT = {
    "final_html": "<html><body>test</body></html>",
    "components_used": [],
    "components_created": ["echarts_bar_chart_001"],
}


def test_run_with_file(tmp_path):
    input_file = tmp_path / "data.json"
    input_file.write_text('[{"month": "Jan", "sales": 1200}]')
    output_file = tmp_path / "out.html"

    with patch("tohtml.__main__.run_pipeline", return_value=PIPELINE_RESULT):
        result = runner.invoke(app, ["run", str(input_file), "--output", str(output_file)])

    assert result.exit_code == 0
    assert output_file.read_text() == PIPELINE_RESULT["final_html"]
    assert "out.html" in result.output


def test_run_with_inline_text(tmp_path):
    output_file = tmp_path / "out.html"

    with patch("tohtml.__main__.run_pipeline", return_value=PIPELINE_RESULT):
        result = runner.invoke(app, ["run", "month,sales\nJan,1200", "--output", str(output_file)])

    assert result.exit_code == 0
    assert output_file.exists()


def test_run_default_output_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    input_file = tmp_path / "data.json"
    input_file.write_text('[{"x": 1}]')

    with patch("tohtml.__main__.run_pipeline", return_value=PIPELINE_RESULT):
        result = runner.invoke(app, ["run", str(input_file)])

    assert result.exit_code == 0
    assert (tmp_path / "output.html").exists()


def test_library_list_empty(tmp_path):
    from tohtml.library.manager import ComponentLibrary
    empty_lib = ComponentLibrary(library_dir=tmp_path / "lib")

    with patch("tohtml.__main__.ComponentLibrary", return_value=empty_lib):
        result = runner.invoke(app, ["library", "list"])

    assert result.exit_code == 0
    assert "empty" in result.output.lower() or "0" in result.output or "no component" in result.output.lower()


def test_library_list_with_components(tmp_path):
    from tohtml.library.manager import ComponentLibrary
    lib = ComponentLibrary(library_dir=tmp_path / "lib")
    lib.save_component("echarts_bar_basic", "<div></div>", {
        "description": "bar chart", "chart_type": "bar",
        "tags": ["bar"], "created_at": "2026-05-28",
    })

    with patch("tohtml.__main__.ComponentLibrary", return_value=lib):
        result = runner.invoke(app, ["library", "list"])

    assert result.exit_code == 0
    assert "echarts_bar_basic" in result.output


def test_library_show(tmp_path):
    from tohtml.library.manager import ComponentLibrary
    lib = ComponentLibrary(library_dir=tmp_path / "lib")
    lib.save_component("echarts_bar_basic", "<div>bar code</div>", {
        "description": "bar chart", "chart_type": "bar",
        "tags": ["bar"], "created_at": "2026-05-28",
    })

    with patch("tohtml.__main__.ComponentLibrary", return_value=lib):
        result = runner.invoke(app, ["library", "show", "echarts_bar_basic"])

    assert result.exit_code == 0
    assert "bar code" in result.output
