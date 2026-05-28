import json
import pytest
from tohtml.library.manager import ComponentLibrary


def test_ensure_dirs_creates_structure(tmp_path):
    lib = ComponentLibrary(library_dir=tmp_path / "lib")
    assert (tmp_path / "lib").exists()
    assert (tmp_path / "lib" / "components").exists()
    assert (tmp_path / "lib" / "index.json").exists()


def test_empty_index_on_init(tmp_library):
    assert tmp_library.list_components() == []


def test_save_and_load_component(tmp_library):
    code = '<div id="c1"></div><script>echarts.init(document.getElementById("c1"));</script>'
    metadata = {
        "description": "basic bar",
        "chart_type": "bar",
        "tags": ["bar", "category"],
        "created_at": "2026-05-28",
    }
    tmp_library.save_component("echarts_bar_basic", code, metadata)

    loaded = tmp_library.load_component("echarts_bar_basic")
    assert loaded == code

    index = tmp_library.list_components()
    assert len(index) == 1
    assert index[0]["id"] == "echarts_bar_basic"
    assert index[0]["chart_type"] == "bar"


def test_save_overwrites_existing(tmp_library):
    meta = {"description": "v1", "chart_type": "bar", "tags": ["bar"], "created_at": "2026-05-28"}
    tmp_library.save_component("comp_a", "<div>v1</div>", meta)
    tmp_library.save_component("comp_a", "<div>v2</div>", {**meta, "description": "v2"})

    assert tmp_library.load_component("comp_a") == "<div>v2</div>"
    assert len(tmp_library.list_components()) == 1
    assert tmp_library.list_components()[0]["description"] == "v2"


def test_increment_use(tmp_library):
    meta = {"description": "x", "chart_type": "line", "tags": ["line"], "created_at": "2026-05-28"}
    tmp_library.save_component("comp_b", "<div></div>", meta)
    tmp_library.increment_use("comp_b")
    tmp_library.increment_use("comp_b")
    assert tmp_library.list_components()[0]["use_count"] == 2


def test_jaccard_exact(tmp_library):
    score = tmp_library._jaccard_score(["bar", "category"], ["bar", "category"])
    assert score == 1.0


def test_jaccard_partial(tmp_library):
    score = tmp_library._jaccard_score(["bar", "category", "comparison"], ["bar", "category"])
    # intersection=2, union=3
    assert abs(score - 2 / 3) < 0.001


def test_jaccard_disjoint(tmp_library):
    score = tmp_library._jaccard_score(["bar"], ["pie"])
    assert score == 0.0


def test_jaccard_empty(tmp_library):
    assert tmp_library._jaccard_score([], []) == 1.0


def test_find_best_match_exact(tmp_library):
    meta = {"description": "bar", "chart_type": "bar", "tags": ["bar", "category"], "created_at": "2026-05-28"}
    tmp_library.save_component("echarts_bar_basic", "<div></div>", meta)

    task = {"chart_type": "bar", "tags": ["bar", "category"]}
    comp_id, score = tmp_library.find_best_match(task)
    assert comp_id == "echarts_bar_basic"
    assert score >= 0.9


def test_find_best_match_similar(tmp_library):
    meta = {"description": "bar", "chart_type": "bar", "tags": ["bar", "category"], "created_at": "2026-05-28"}
    tmp_library.save_component("echarts_bar_basic", "<div></div>", meta)

    task = {"chart_type": "bar", "tags": ["bar", "stacked"]}
    comp_id, score = tmp_library.find_best_match(task)
    assert comp_id == "echarts_bar_basic"
    assert 0.5 <= score < 0.9


def test_find_best_match_no_match(tmp_library):
    meta = {"description": "bar", "chart_type": "bar", "tags": ["bar"], "created_at": "2026-05-28"}
    tmp_library.save_component("echarts_bar_basic", "<div></div>", meta)

    task = {"chart_type": "scatter", "tags": ["scatter", "correlation"]}
    comp_id, score = tmp_library.find_best_match(task)
    assert score < 0.5


def test_find_best_match_empty_library(tmp_library):
    comp_id, score = tmp_library.find_best_match({"chart_type": "bar", "tags": ["bar"]})
    assert comp_id is None
    assert score == 0.0


def test_load_component_rejects_path_traversal(tmp_library):
    import pytest
    with pytest.raises(ValueError, match="Invalid component_id"):
        tmp_library.load_component("../../etc/passwd")
