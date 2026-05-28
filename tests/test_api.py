from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from tohtml.api import app

client = TestClient(app)

PIPELINE_RESULT = {
    "final_html": "<html><body>chart</body></html>",
    "components_used": ["echarts_bar_basic"],
    "components_created": [],
}


def test_analyze_returns_html():
    with patch("tohtml.api.run_pipeline_async", new_callable=AsyncMock, return_value=PIPELINE_RESULT):
        response = client.post("/analyze", json={"data": "month,sales\nJan,1200", "format": "text"})

    assert response.status_code == 200
    body = response.json()
    assert body["html"] == PIPELINE_RESULT["final_html"]
    assert body["components_used"] == ["echarts_bar_basic"]
    assert body["components_created"] == []


def test_analyze_with_json_format():
    with patch("tohtml.api.run_pipeline_async", new_callable=AsyncMock, return_value=PIPELINE_RESULT):
        response = client.post(
            "/analyze",
            json={"data": '[{"month":"Jan","sales":1200}]', "format": "json"},
        )

    assert response.status_code == 200


def test_analyze_missing_data_returns_422():
    response = client.post("/analyze", json={"format": "text"})
    assert response.status_code == 422


def test_library_list_empty(tmp_path):
    from tohtml.library.manager import ComponentLibrary
    empty_lib = ComponentLibrary(library_dir=tmp_path / "lib")

    with patch("tohtml.api.ComponentLibrary", return_value=empty_lib):
        response = client.get("/library")

    assert response.status_code == 200
    assert response.json() == []


def test_library_list_with_components(tmp_path):
    from tohtml.library.manager import ComponentLibrary
    lib = ComponentLibrary(library_dir=tmp_path / "lib")
    lib.save_component("echarts_bar_basic", "<div></div>", {
        "description": "bar", "chart_type": "bar",
        "tags": ["bar"], "created_at": "2026-05-28",
    })

    with patch("tohtml.api.ComponentLibrary", return_value=lib):
        response = client.get("/library")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == "echarts_bar_basic"


def test_library_get_component(tmp_path):
    from tohtml.library.manager import ComponentLibrary
    lib = ComponentLibrary(library_dir=tmp_path / "lib")
    lib.save_component("echarts_bar_basic", "<div>bar</div>", {
        "description": "bar", "chart_type": "bar",
        "tags": ["bar"], "created_at": "2026-05-28",
    })

    with patch("tohtml.api.ComponentLibrary", return_value=lib):
        response = client.get("/library/echarts_bar_basic")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "echarts_bar_basic"
    assert data["source"] == "<div>bar</div>"


def test_library_get_missing_component(tmp_path):
    from tohtml.library.manager import ComponentLibrary
    empty_lib = ComponentLibrary(library_dir=tmp_path / "lib")

    with patch("tohtml.api.ComponentLibrary", return_value=empty_lib):
        response = client.get("/library/nonexistent")

    assert response.status_code == 404
