# Data Viz Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a multi-agent LangGraph pipeline that transforms arbitrary text/JSON into a previewable ECharts HTML page, with a self-evolving component library exposed via Typer CLI and FastAPI.

**Architecture:** Four LangGraph nodes (Analyzer → Planner → Component Agents [parallel via Send API] → Assembler); a persistent local component library that accumulates ECharts snippets with three-tier matching (exact reuse / derived adaptation / from-scratch generation); CLI via Typer + REST API via FastAPI.

**Tech Stack:** Python 3.11+, uv, LangChain ≥0.3, LangGraph ≥0.2, langchain-openai, OpenAI GPT-4o, FastAPI, Uvicorn, Typer, python-dotenv, pytest

---

## File Map

| File | Responsibility |
|---|---|
| `pyproject.toml` | uv project config, deps, entry point |
| `.env.example` | OPENAI_API_KEY placeholder |
| `src/tohtml/__init__.py` | package marker |
| `src/tohtml/state.py` | `PipelineState` TypedDict with operator.add reducers |
| `src/tohtml/graph.py` | LangGraph graph wiring + `run_pipeline()` |
| `src/tohtml/__main__.py` | Typer CLI (`run`, `library list/show`) |
| `src/tohtml/api.py` | FastAPI app (`POST /analyze`, `GET /library`) |
| `src/tohtml/agents/__init__.py` | package marker |
| `src/tohtml/agents/analyzer.py` | Analyzer Agent: classifies data, recommends charts |
| `src/tohtml/agents/planner.py` | Planner Agent: produces `ComponentTask` list |
| `src/tohtml/agents/component_agent.py` | Component Agent: 3-tier library + generation |
| `src/tohtml/agents/assembler.py` | Assembler Agent: assembles final HTML |
| `src/tohtml/library/__init__.py` | package marker |
| `src/tohtml/library/manager.py` | ComponentLibrary CRUD + Jaccard matching |
| `src/tohtml/component_library/index.json` | initial empty index |
| `src/tohtml/component_library/components/` | generated .html snippet files |
| `tests/conftest.py` | shared fixtures (tmp_library, mock_llm_response) |
| `tests/test_library.py` | unit tests for ComponentLibrary |
| `tests/test_analyzer.py` | unit tests for Analyzer Agent (mocked LLM) |
| `tests/test_planner.py` | unit tests for Planner Agent (mocked LLM) |
| `tests/test_component_agent.py` | unit tests for Component Agent (mocked LLM + library) |
| `tests/test_assembler.py` | unit tests for Assembler Agent |
| `tests/test_pipeline.py` | integration test for full graph (all agents mocked) |
| `tests/test_cli.py` | CLI tests via typer.testing.CliRunner |
| `tests/test_api.py` | API tests via fastapi.testclient.TestClient |

---

## Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `src/tohtml/__init__.py`
- Create: `src/tohtml/agents/__init__.py`
- Create: `src/tohtml/library/__init__.py`
- Create: `src/tohtml/component_library/index.json`
- Create: `src/tohtml/component_library/components/.gitkeep`
- Create: `tests/__init__.py`

- [ ] **Step 1: Initialize uv project**

```bash
cd /Users/malunan/Desktop/code/toHtml
uv init --package .
```

Expected: creates `pyproject.toml`, `src/tohtml/__init__.py`, `.python-version`, `README.md`

- [ ] **Step 2: Overwrite pyproject.toml with full config**

Replace the generated `pyproject.toml` with:

```toml
[project]
name = "tohtml"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "langchain>=0.3",
    "langgraph>=0.2",
    "langchain-openai>=0.2",
    "fastapi>=0.115",
    "uvicorn[standard]>=0.30",
    "typer>=0.12",
    "python-dotenv>=1.0",
]

[project.scripts]
tohtml = "tohtml.__main__:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/tohtml"]

[tool.uv]
dev-dependencies = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "httpx>=0.27",
]
```

- [ ] **Step 3: Install dependencies**

```bash
cd /Users/malunan/Desktop/code/toHtml
uv sync
```

Expected: creates `.venv`, installs all packages. No errors.

- [ ] **Step 4: Create .env.example**

```
OPENAI_API_KEY=sk-your-key-here
```

- [ ] **Step 5: Create package markers and component library init**

Create `src/tohtml/agents/__init__.py` — empty file.

Create `src/tohtml/library/__init__.py` — empty file.

Create `src/tohtml/component_library/index.json`:
```json
[]
```

Create `src/tohtml/component_library/components/.gitkeep` — empty file.

Create `tests/__init__.py` — empty file.

- [ ] **Step 6: Verify imports work**

```bash
cd /Users/malunan/Desktop/code/toHtml
uv run python -c "import tohtml; print('ok')"
```

Expected: prints `ok`

- [ ] **Step 7: Commit**

```bash
git init
git add pyproject.toml .env.example src/ tests/
git commit -m "feat: scaffold tohtml project with uv"
```

---

## Task 2: PipelineState

**Files:**
- Create: `src/tohtml/state.py`
- Create: `tests/test_state.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_state.py`:

```python
import operator
from typing import get_type_hints, get_args, Annotated
from tohtml.state import PipelineState


def test_pipeline_state_has_required_fields():
    hints = PipelineState.__annotations__
    assert "raw_input" in hints
    assert "input_type" in hints
    assert "analysis" in hints
    assert "tasks" in hints
    assert "components" in hints
    assert "components_used" in hints
    assert "components_created" in hints
    assert "final_html" in hints


def test_components_uses_operator_add_reducer():
    """components, components_used, components_created must use operator.add for LangGraph fanin."""
    hints = PipelineState.__annotations__
    for field in ("components", "components_used", "components_created"):
        annotation = hints[field]
        args = get_args(annotation)
        assert args[1] is operator.add, f"{field} must use operator.add reducer"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /Users/malunan/Desktop/code/toHtml
uv run pytest tests/test_state.py -v
```

Expected: `ModuleNotFoundError` or `ImportError` — `state` not defined yet.

- [ ] **Step 3: Implement state.py**

Create `src/tohtml/state.py`:

```python
import operator
from typing import Annotated, TypedDict


class PipelineState(TypedDict):
    raw_input: str                                      # set at entry point
    input_type: str                                     # "text"|"json" — set by Analyzer
    analysis: dict                                      # Analyzer output
    tasks: list[dict]                                   # Planner output
    components: Annotated[list[str], operator.add]      # fanin: HTML snippets
    components_used: Annotated[list[str], operator.add] # fanin: reused component ids
    components_created: Annotated[list[str], operator.add]  # fanin: new component ids
    final_html: str                                     # Assembler output
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/test_state.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/tohtml/state.py tests/test_state.py
git commit -m "feat: add PipelineState with operator.add reducers for fanin"
```

---

## Task 3: Component Library Manager

**Files:**
- Create: `src/tohtml/library/manager.py`
- Create: `tests/conftest.py`
- Create: `tests/test_library.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/conftest.py`:

```python
import pytest
from pathlib import Path
from tohtml.library.manager import ComponentLibrary


@pytest.fixture
def tmp_library(tmp_path):
    """A ComponentLibrary backed by a temporary directory."""
    return ComponentLibrary(library_dir=tmp_path / "component_library")
```

Create `tests/test_library.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_library.py -v
```

Expected: `ModuleNotFoundError` — `manager` not defined yet.

- [ ] **Step 3: Implement manager.py**

Create `src/tohtml/library/manager.py`:

```python
import json
from pathlib import Path
from typing import Optional


class ComponentLibrary:
    def __init__(self, library_dir: Optional[Path] = None):
        if library_dir is None:
            library_dir = Path(__file__).parent.parent / "component_library"
        self.library_dir = Path(library_dir)
        self.index_file = self.library_dir / "index.json"
        self.components_dir = self.library_dir / "components"
        self._ensure_dirs()

    def _ensure_dirs(self):
        self.library_dir.mkdir(parents=True, exist_ok=True)
        self.components_dir.mkdir(parents=True, exist_ok=True)
        if not self.index_file.exists():
            self.index_file.write_text("[]", encoding="utf-8")

    def _load_index(self) -> list[dict]:
        return json.loads(self.index_file.read_text(encoding="utf-8"))

    def _save_index(self, index: list[dict]):
        self.index_file.write_text(
            json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def _jaccard_score(self, tags_a: list[str], tags_b: list[str]) -> float:
        set_a, set_b = set(tags_a), set(tags_b)
        if not set_a and not set_b:
            return 1.0
        if not set_a or not set_b:
            return 0.0
        return len(set_a & set_b) / len(set_a | set_b)

    def find_best_match(self, task: dict) -> tuple[Optional[str], float]:
        """Return (component_id, score). ≥0.9 exact, 0.5-0.9 similar, <0.5 no match."""
        index = self._load_index()
        best_id: Optional[str] = None
        best_score = 0.0
        for entry in index:
            type_bonus = 0.3 if entry.get("chart_type") == task.get("chart_type") else 0.0
            tag_score = self._jaccard_score(
                entry.get("tags", []), task.get("tags", [])
            )
            score = min(1.0, tag_score + type_bonus)
            if score > best_score:
                best_score = score
                best_id = entry["id"]
        return best_id, best_score

    def load_component(self, component_id: str) -> str:
        path = self.components_dir / f"{component_id}.html"
        return path.read_text(encoding="utf-8")

    def save_component(self, component_id: str, code: str, metadata: dict):
        path = self.components_dir / f"{component_id}.html"
        path.write_text(code, encoding="utf-8")
        index = self._load_index()
        index = [e for e in index if e["id"] != component_id]
        index.append({"id": component_id, "use_count": 0, **metadata})
        self._save_index(index)

    def increment_use(self, component_id: str):
        index = self._load_index()
        for entry in index:
            if entry["id"] == component_id:
                entry["use_count"] = entry.get("use_count", 0) + 1
        self._save_index(index)

    def list_components(self) -> list[dict]:
        return self._load_index()

    def get_component_meta(self, component_id: str) -> Optional[dict]:
        for entry in self._load_index():
            if entry["id"] == component_id:
                return entry
        return None
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_library.py -v
```

Expected: all 12 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/tohtml/library/manager.py tests/conftest.py tests/test_library.py
git commit -m "feat: add ComponentLibrary with Jaccard matching and 3-tier scoring"
```

---

## Task 4: Analyzer Agent

**Files:**
- Create: `src/tohtml/agents/analyzer.py`
- Create: `tests/test_analyzer.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_analyzer.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_analyzer.py -v
```

Expected: `ModuleNotFoundError` — `analyzer` not defined yet.

- [ ] **Step 3: Implement analyzer.py**

Create `src/tohtml/agents/analyzer.py`:

```python
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from ..state import PipelineState

_SYSTEM_PROMPT = """\
You are a data analyst. Given raw data (text or JSON), analyze it and respond with valid JSON only.

Response structure (no markdown, no extra text):
{
  "input_type": "json" | "text",
  "fields": [{"name": "...", "type": "numeric|categorical|temporal|text", "sample_values": [...]}],
  "data_summary": "one-sentence description",
  "chart_recommendations": [
    {
      "chart_type": "bar|line|pie|scatter|heatmap",
      "title": "...",
      "description": "...",
      "x_field": "...",
      "y_field": "...",
      "tags": ["..."],
      "layout": "full" | "half"
    }
  ]
}"""


def run_analyzer(state: PipelineState) -> dict:
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=f"Analyze this data:\n\n{state['raw_input']}"),
    ]
    response = llm.invoke(messages)
    content = response.content.strip()

    # Strip markdown code fences if present
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0].strip()

    analysis = json.loads(content)
    return {
        "input_type": analysis.get("input_type", "text"),
        "analysis": analysis,
    }
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_analyzer.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/tohtml/agents/analyzer.py tests/test_analyzer.py
git commit -m "feat: add Analyzer agent with data classification and chart recommendations"
```

---

## Task 5: Planner Agent

**Files:**
- Create: `src/tohtml/agents/planner.py`
- Create: `tests/test_planner.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_planner.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_planner.py -v
```

Expected: `ModuleNotFoundError` — `planner` not defined yet.

- [ ] **Step 3: Implement planner.py**

Create `src/tohtml/agents/planner.py`:

```python
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from ..state import PipelineState

_SYSTEM_PROMPT = """\
You are a data visualization planner. Given a data analysis result and raw data, produce a JSON array
of ComponentTask objects — one per chart. Slice the actual data values from the raw input.

Each task must follow this schema:
[
  {
    "task_id": "chart_001",
    "chart_type": "bar|line|pie|scatter|heatmap|table",
    "title": "...",
    "description": "axis mappings, tooltip config, any special requirements",
    "data_slice": {"x": [...], "y": [...]} (or relevant data structure),
    "tags": ["bar", "category", ...],
    "layout": "full" | "half"
  }
]

Respond with a JSON array only. No markdown, no extra text."""


def run_planner(state: PipelineState) -> dict:
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Analysis:\n{json.dumps(state['analysis'], ensure_ascii=False)}\n\n"
                f"Raw data:\n{state['raw_input']}"
            )
        ),
    ]
    response = llm.invoke(messages)
    content = response.content.strip()

    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0].strip()

    tasks = json.loads(content)

    if not tasks:
        tasks = [
            {
                "task_id": "chart_001",
                "chart_type": "table",
                "title": "数据概览",
                "description": "原始数据表格展示",
                "data_slice": {"raw": state["raw_input"]},
                "tags": ["table"],
                "layout": "full",
            }
        ]

    return {"tasks": tasks}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_planner.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/tohtml/agents/planner.py tests/test_planner.py
git commit -m "feat: add Planner agent with ComponentTask generation and fallback"
```

---

## Task 6: Component Agent

**Files:**
- Create: `src/tohtml/agents/component_agent.py`
- Create: `tests/test_component_agent.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_component_agent.py`:

```python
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
            snippet, action, comp_id = run_component_agent(TASK)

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
            snippet, action, comp_id = run_component_agent(TASK)

    assert action == "derived"
    assert snippet == NEW_SNIPPET
    assert MockLLM.return_value.invoke.call_count == 1  # LLM adapts existing


def test_no_match_generates_from_scratch(tmp_library):
    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(NEW_SNIPPET)
            snippet, action, comp_id = run_component_agent(TASK)

    assert action == "generated"
    assert snippet == NEW_SNIPPET
    assert MockLLM.return_value.invoke.call_count == 1


def test_generated_component_saved_to_library(tmp_library):
    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(NEW_SNIPPET)
            snippet, action, comp_id = run_component_agent(TASK)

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
            snippet, action, comp_id = run_component_agent(TASK)

    assert action == "derived"
    saved_meta = tmp_library.get_component_meta(comp_id)
    assert saved_meta["parent_id"] == "echarts_bar_basic"


def test_strips_markdown_from_llm_output(tmp_library):
    wrapped = "```html\n" + NEW_SNIPPET + "\n```"
    with patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):
        with patch("tohtml.agents.component_agent.ChatOpenAI") as MockLLM:
            MockLLM.return_value = _make_mock_llm(wrapped)
            snippet, action, comp_id = run_component_agent(TASK)

    assert snippet == NEW_SNIPPET
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_component_agent.py -v
```

Expected: `ModuleNotFoundError` — `component_agent` not defined yet.

- [ ] **Step 3: Implement component_agent.py**

Create `src/tohtml/agents/component_agent.py`:

```python
import re
from datetime import date
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from ..library.manager import ComponentLibrary

_library = ComponentLibrary()

_GENERATE_SYSTEM = """\
You are an ECharts expert. Generate a self-contained HTML snippet for a chart.

Rules:
- Output ONLY the HTML snippet (no full HTML page, no markdown)
- Div id must match the task_id provided
- Style: width:100%;height:400px
- Call echarts.init() — ECharts CDN is already loaded on the page
- Inject the actual data values provided

Format:
<div id="{task_id}" style="width:100%;height:400px;"></div>
<script>
  const {task_id} = echarts.init(document.getElementById('{task_id}'));
  {task_id}.setOption({ ... });
</script>"""

_ADAPT_PROMPT = """\
You are an ECharts expert. Adapt the following existing ECharts component for a new task.

Existing component:
{existing_code}

New task_id: {task_id}
New task description: {description}
New data: {data_slice}

Rules:
- Replace ALL occurrences of the old div id and JS variable name with "{task_id}"
- Inject the new data values
- Adjust chart options to fit the new description
- Output ONLY the modified HTML snippet (no markdown, no full page)"""


def _strip_markdown(content: str) -> str:
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0].strip()
    return content


def _make_component_id(task: dict) -> str:
    return f"echarts_{task.get('chart_type', 'chart')}_{task.get('task_id', 'x')}"


def run_component_agent(
    task: dict,
    library: ComponentLibrary = None,
) -> tuple[str, str, str]:
    """
    Returns (snippet, action, component_id).
    action: "reused" | "derived" | "generated"
    """
    lib = library if library is not None else _library
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    best_id, score = lib.find_best_match(task)
    task_id = task["task_id"]

    if best_id and score >= 0.9:
        # Exact match — reuse, swap id references
        code = lib.load_component(best_id)
        old_id_pattern = r'id="[^"]*"'
        code = re.sub(old_id_pattern, f'id="{task_id}"', code, count=1)
        code = re.sub(r"const \w+ = echarts", f"const {task_id} = echarts", code)
        code = re.sub(r"\b\w+\.setOption", f"{task_id}.setOption", code)
        lib.increment_use(best_id)
        return code, "reused", best_id

    elif best_id and score >= 0.5:
        # Similar match — derive/adapt via LLM
        existing_code = lib.load_component(best_id)
        import json
        response = llm.invoke(
            [
                HumanMessage(
                    content=_ADAPT_PROMPT.format(
                        existing_code=existing_code,
                        task_id=task_id,
                        description=task.get("description", ""),
                        data_slice=json.dumps(task.get("data_slice", {}), ensure_ascii=False),
                    )
                )
            ]
        )
        code = _strip_markdown(response.content)
        new_id = _make_component_id(task)
        import datetime
        lib.save_component(
            new_id,
            code,
            {
                "parent_id": best_id,
                "description": task.get("description", ""),
                "chart_type": task.get("chart_type", ""),
                "tags": task.get("tags", []),
                "created_at": str(datetime.date.today()),
            },
        )
        return code, "derived", new_id

    else:
        # No match — generate from scratch
        import json
        system = _GENERATE_SYSTEM.replace("{task_id}", task_id)
        response = llm.invoke(
            [
                SystemMessage(content=system),
                HumanMessage(
                    content=(
                        f"Task: {task.get('description', '')}\n"
                        f"Data: {json.dumps(task.get('data_slice', {}), ensure_ascii=False)}"
                    )
                ),
            ]
        )
        code = _strip_markdown(response.content)
        new_id = _make_component_id(task)
        import datetime
        lib.save_component(
            new_id,
            code,
            {
                "description": task.get("description", ""),
                "chart_type": task.get("chart_type", ""),
                "tags": task.get("tags", []),
                "created_at": str(datetime.date.today()),
            },
        )
        return code, "generated", new_id
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_component_agent.py -v
```

Expected: 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/tohtml/agents/component_agent.py tests/test_component_agent.py
git commit -m "feat: add Component agent with 3-tier matching (reuse/derive/generate)"
```

---

## Task 7: Assembler Agent

**Files:**
- Create: `src/tohtml/agents/assembler.py`
- Create: `tests/test_assembler.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_assembler.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_assembler.py -v
```

Expected: `ModuleNotFoundError` — `assembler` not defined yet.

- [ ] **Step 3: Implement assembler.py**

Create `src/tohtml/agents/assembler.py`:

```python
from datetime import datetime

from ..state import PipelineState

_ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"

_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <script src="{echarts_cdn}"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; padding: 20px; }}
    h1 {{ text-align: center; margin-bottom: 12px; color: #333; font-size: 22px; }}
    .generated-at {{ text-align: center; color: #999; font-size: 12px; margin-bottom: 24px; }}
    .grid {{ display: grid; grid-template-columns: repeat(12, 1fr); gap: 16px; }}
    .col-full {{ grid-column: span 12; background: #fff; border-radius: 8px; padding: 16px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
    .col-half {{ grid-column: span 6; background: #fff; border-radius: 8px; padding: 16px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
    .chart-title {{ font-size: 14px; font-weight: 600; color: #444; margin-bottom: 8px; }}
    @media (max-width: 768px) {{ .col-half {{ grid-column: span 12; }} }}
  </style>
</head>
<body>
  <h1>{title}</h1>
  <p class="generated-at">Generated at {generated_at}</p>
  <div class="grid">
{grid_items}
  </div>
</body>
</html>"""


def run_assembler(state: PipelineState) -> dict:
    tasks = state.get("tasks", [])
    components = state.get("components", [])

    grid_items = []
    for i, snippet in enumerate(components):
        task = tasks[i] if i < len(tasks) else {}
        col_class = "col-full" if task.get("layout", "full") == "full" else "col-half"
        chart_title = task.get("title", f"图表 {i + 1}")
        grid_items.append(
            f'    <div class="{col_class}">'
            f'<p class="chart-title">{chart_title}</p>'
            f"{snippet}"
            f"</div>"
        )

    raw_summary = state.get("analysis", {}).get("data_summary", "数据可视化报告")
    title = raw_summary[:60]

    final_html = _HTML_TEMPLATE.format(
        title=title,
        echarts_cdn=_ECHARTS_CDN,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        grid_items="\n".join(grid_items),
    )
    return {"final_html": final_html}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_assembler.py -v
```

Expected: 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/tohtml/agents/assembler.py tests/test_assembler.py
git commit -m "feat: add Assembler agent with responsive CSS grid and ECharts CDN"
```

---

## Task 8: LangGraph Pipeline

**Files:**
- Create: `src/tohtml/graph.py`
- Create: `tests/test_pipeline.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_pipeline.py`:

```python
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
         patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):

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
         patch("tohtml.agents.component_agent.ComponentLibrary", return_value=tmp_library):

        MockA.return_value = _mock_llm(ANALYSIS_JSON)
        MockP.return_value = _mock_llm(TASKS_JSON)
        MockC.return_value = _mock_llm(SNIPPET)

        result = run_pipeline('[{"month": "Jan", "sales": 1200}]')

    assert len(result["components_created"]) >= 1
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_pipeline.py -v
```

Expected: `ModuleNotFoundError` — `graph` not defined yet.

- [ ] **Step 3: Implement graph.py**

Create `src/tohtml/graph.py`:

```python
from langgraph.graph import StateGraph, END
from langgraph.types import Send

from .state import PipelineState
from .agents.analyzer import run_analyzer
from .agents.planner import run_planner
from .agents.component_agent import run_component_agent
from .agents.assembler import run_assembler


def _planner_node(state: PipelineState) -> dict:
    return run_planner(state)


def _route_to_components(state: PipelineState) -> list[Send]:
    """Fanout: send each task to a separate component_agent node invocation."""
    return [Send("component_agent", task) for task in state["tasks"]]


def _component_agent_node(task: dict) -> dict:
    snippet, action, comp_id = run_component_agent(task)
    result: dict = {"components": [snippet]}
    if action == "reused":
        result["components_used"] = [comp_id]
    else:
        result["components_created"] = [comp_id]
    return result


def _build_graph():
    builder = StateGraph(PipelineState)

    builder.add_node("analyzer", run_analyzer)
    builder.add_node("planner", _planner_node)
    builder.add_node("component_agent", _component_agent_node)
    builder.add_node("assembler", run_assembler)

    builder.set_entry_point("analyzer")
    builder.add_edge("analyzer", "planner")
    builder.add_conditional_edges("planner", _route_to_components, ["component_agent"])
    builder.add_edge("component_agent", "assembler")
    builder.add_edge("assembler", END)

    return builder.compile()


_pipeline = _build_graph()


def run_pipeline(raw_input: str) -> PipelineState:
    """Run the full pipeline and return the final state."""
    initial: PipelineState = {
        "raw_input": raw_input,
        "input_type": "",
        "analysis": {},
        "tasks": [],
        "components": [],
        "components_used": [],
        "components_created": [],
        "final_html": "",
    }
    return _pipeline.invoke(initial)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_pipeline.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Run full test suite to confirm no regressions**

```bash
uv run pytest -v
```

Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add src/tohtml/graph.py tests/test_pipeline.py
git commit -m "feat: wire LangGraph pipeline with parallel fanout via Send API"
```

---

## Task 9: CLI Interface

**Files:**
- Create: `src/tohtml/__main__.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_cli.py`:

```python
import json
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_cli.py -v
```

Expected: `ModuleNotFoundError` — `__main__` CLI not defined yet.

- [ ] **Step 3: Implement __main__.py**

Create `src/tohtml/__main__.py`:

```python
from pathlib import Path
import typer
from dotenv import load_dotenv

load_dotenv()

from .graph import run_pipeline
from .library.manager import ComponentLibrary

app = typer.Typer(help="tohtml — convert data to interactive HTML charts")
library_app = typer.Typer(help="Manage the component library")
app.add_typer(library_app, name="library")


@app.command()
def run(
    source: str = typer.Argument(..., help="Path to JSON/text file, or inline data string"),
    output: Path = typer.Option(Path("output.html"), "--output", "-o", help="Output HTML file path"),
):
    """Analyze data and generate an ECharts HTML visualization."""
    src_path = Path(source)
    if src_path.exists():
        raw_input = src_path.read_text(encoding="utf-8")
    else:
        raw_input = source

    typer.echo("Running pipeline...")
    result = run_pipeline(raw_input)

    output.write_text(result["final_html"], encoding="utf-8")
    used = len(result.get("components_used", []))
    created = len(result.get("components_created", []))
    typer.echo(f"Done! Output: {output}")
    typer.echo(f"Components reused: {used}, newly created: {created}")


@library_app.command("list")
def library_list():
    """List all components in the library."""
    lib = ComponentLibrary()
    components = lib.list_components()
    if not components:
        typer.echo("Component library is empty.")
        return
    typer.echo(f"{'ID':<40} {'Type':<12} {'Uses':<6} Description")
    typer.echo("-" * 80)
    for c in components:
        typer.echo(
            f"{c['id']:<40} {c.get('chart_type','?'):<12} "
            f"{c.get('use_count', 0):<6} {c.get('description', '')}"
        )


@library_app.command("show")
def library_show(component_id: str = typer.Argument(..., help="Component ID to display")):
    """Show the source code of a component."""
    lib = ComponentLibrary()
    meta = lib.get_component_meta(component_id)
    if meta is None:
        typer.echo(f"Component '{component_id}' not found.", err=True)
        raise typer.Exit(code=1)
    import json
    typer.echo(json.dumps(meta, indent=2, ensure_ascii=False))
    typer.echo("\n--- Source ---")
    typer.echo(lib.load_component(component_id))


if __name__ == "__main__":
    app()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_cli.py -v
```

Expected: 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/tohtml/__main__.py tests/test_cli.py
git commit -m "feat: add Typer CLI with run and library subcommands"
```

---

## Task 10: FastAPI Interface

**Files:**
- Create: `src/tohtml/api.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_api.py`:

```python
from unittest.mock import patch
from fastapi.testclient import TestClient
from tohtml.api import app

client = TestClient(app)

PIPELINE_RESULT = {
    "final_html": "<html><body>chart</body></html>",
    "components_used": ["echarts_bar_basic"],
    "components_created": [],
}


def test_analyze_returns_html():
    with patch("tohtml.api.run_pipeline", return_value=PIPELINE_RESULT):
        response = client.post("/analyze", json={"data": "month,sales\nJan,1200", "format": "text"})

    assert response.status_code == 200
    body = response.json()
    assert body["html"] == PIPELINE_RESULT["final_html"]
    assert body["components_used"] == ["echarts_bar_basic"]
    assert body["components_created"] == []


def test_analyze_with_json_format():
    with patch("tohtml.api.run_pipeline", return_value=PIPELINE_RESULT):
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_api.py -v
```

Expected: `ModuleNotFoundError` — `api` not defined yet.

- [ ] **Step 3: Implement api.py**

Create `src/tohtml/api.py`:

```python
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .graph import run_pipeline
from .library.manager import ComponentLibrary

app = FastAPI(title="tohtml API", description="Convert data to ECharts HTML visualizations")


class AnalyzeRequest(BaseModel):
    data: str
    format: str = "text"  # "text" | "json"


class AnalyzeResponse(BaseModel):
    html: str
    components_used: list[str]
    components_created: list[str]


class ComponentDetail(BaseModel):
    id: str
    source: str
    description: str = ""
    chart_type: str = ""
    tags: list[str] = []
    parent_id: str | None = None
    use_count: int = 0
    created_at: str = ""


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    result = run_pipeline(request.data)
    return AnalyzeResponse(
        html=result["final_html"],
        components_used=result.get("components_used", []),
        components_created=result.get("components_created", []),
    )


@app.get("/library", response_model=list[dict])
def list_library() -> list[dict]:
    lib = ComponentLibrary()
    return lib.list_components()


@app.get("/library/{component_id}", response_model=ComponentDetail)
def get_component(component_id: str) -> ComponentDetail:
    lib = ComponentLibrary()
    meta = lib.get_component_meta(component_id)
    if meta is None:
        raise HTTPException(status_code=404, detail=f"Component '{component_id}' not found")
    source = lib.load_component(component_id)
    return ComponentDetail(source=source, **meta)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_api.py -v
```

Expected: 7 tests PASS.

- [ ] **Step 5: Run full test suite**

```bash
uv run pytest -v
```

Expected: all tests PASS (no failures, no errors).

- [ ] **Step 6: Smoke test CLI**

Create a `.env` file with your OpenAI key, then:

```bash
echo 'OPENAI_API_KEY=your-key' > .env
echo '[{"month":"Jan","sales":1200},{"month":"Feb","sales":1500},{"month":"Mar","sales":1800}]' > sample.json
uv run tohtml run sample.json --output result.html
open result.html    # macOS — should open browser showing ECharts bar chart
```

Expected: browser opens, page shows a responsive bar chart.

- [ ] **Step 7: Final commit**

```bash
git add src/tohtml/api.py tests/test_api.py
git commit -m "feat: add FastAPI with /analyze and /library endpoints"
```

---

## Self-Review Checklist

- [x] **Spec coverage:** Analyzer ✓, Planner ✓, Component Agent (3-tier) ✓, Assembler ✓, LangGraph fanout ✓, CLI ✓, FastAPI ✓, component library ✓, `parent_id` lineage ✓, ECharts CDN before snippets ✓
- [x] **Placeholders:** none — all steps include complete code
- [x] **Type consistency:** `run_component_agent` returns `tuple[str, str, str]` used consistently in Task 6 and Task 8; `PipelineState` fields match across all agents
- [x] **Reducer fields:** `components`, `components_used`, `components_created` all use `Annotated[list[str], operator.add]` in state — consistent with `_component_agent_node` returning `{"components": [snippet]}` etc.
