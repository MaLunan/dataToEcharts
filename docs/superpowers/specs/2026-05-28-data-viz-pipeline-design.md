# Data Viz Pipeline — Design Spec
**Date:** 2026-05-28
**Stack:** Python (uv), LangChain + LangGraph, OpenAI GPT-4o, ECharts

---

## Overview

A multi-agent pipeline that accepts arbitrary text or JSON data, intelligently classifies it, generates appropriate ECharts visualizations, and outputs a single previewable HTML file.
Exposes both a CLI and a FastAPI service.

---

## Architecture

### Agent Pipeline (LangGraph State Graph)

```
[Analyzer] → [Planner] → [Component Agents × N (parallel)] → [Assembler]
                              ↕
                       [Component Library]
```

Parallel fanout is implemented via LangGraph's **`Send` API**: the Planner node returns `[Send("component_agent", task) for task in tasks]`, spawning one subgraph invocation per task. Results are collected back into `state.components` before Assembler runs.

**State object** flows through the graph:

```python
class PipelineState(TypedDict):
    raw_input: str          # original user input (set at entry point)
    input_type: str         # "text" | "json" — detected and set by Analyzer
    analysis: dict          # Analyzer output: field classifications, chart recommendations
    tasks: list[dict]       # Planner output: one task per chart component
    components: list[str]   # Component Agent outputs: HTML snippets
    final_html: str         # Assembler output
```

---

## Agents

### 1. Analyzer Agent (`agents/analyzer.py`)

**Input:** `raw_input`, `input_type`
**Output:** `analysis` dict

Responsibilities:
- Parse input (detect JSON vs plain text)
- Identify data fields, types (numeric, categorical, temporal, text)
- Recommend chart types per field combination (bar, line, pie, scatter, heatmap, etc.)
- Produce structured `analysis` with: `fields`, `chart_recommendations[]`, `data_summary`

Prompt strategy: System prompt describing data analysis task + few-shot examples of `analysis` JSON structure.

---

### 2. Planner Agent (`agents/planner.py`)

**Input:** `analysis`, `raw_input`
**Output:** `tasks` list

Responsibilities:
- Read chart recommendations from Analyzer
- Create one `ComponentTask` per visualization:
  ```json
  {
    "task_id": "chart_001",
    "chart_type": "bar",
    "title": "月度销售额对比",
    "description": "类目x轴(月份), 数值y轴(销售额), 支持tooltip",
    "data_slice": { "x": [...], "y": [...] },
    "tags": ["bar", "category", "comparison"]
  }
  ```
- Assign layout hints (full-width, half-width) for assembler

---

### 3. Component Agent (`agents/component_agent.py`)

**Input:** single `ComponentTask`
**Output:** HTML/JS snippet string

**Three-tier matching:**

1. **Exact match** (tag + chart_type match score ≥ 0.9): load component, inject data, return
2. **Similar match** (score 0.5–0.9): load nearest component as base, ask GPT-4o to derive/adapt it for current task, save derived component to library with `parent_id`
3. **No match** (score < 0.5): GPT-4o generates full ECharts component from scratch, save to library

**Similarity scoring:** keyword/tag overlap (Jaccard) + chart_type equality bonus.
No embedding model required — keeps dependencies minimal.

Component snippet format:
```html
<div id="chart_001" style="width:100%;height:400px;"></div>
<script>
  const chart_001 = echarts.init(document.getElementById('chart_001'));
  chart_001.setOption({ /* ECharts option */ });
</script>
```

---

### 4. Assembler Agent (`agents/assembler.py`)

**Input:** `tasks` (layout hints), `components` list
**Output:** `final_html`

Responsibilities:
- Arrange components in responsive CSS grid layout based on layout hints
- Inject ECharts CDN `<script>` tag **before** all component snippets (components call `echarts.init()` which requires ECharts already loaded)
- Add page title, timestamp, basic styling
- Output a single self-contained HTML file (no external dependencies beyond ECharts CDN)

---

## Component Library (`library/`)

**Storage:**
```
component_library/
  index.json          # metadata for all components
  components/
    echarts_bar_basic.html    # each file: <div> container + <script> with echarts.init()
    echarts_pie_donut.html
    ...
```

**`index.json` entry:**
```json
{
  "id": "echarts_bar_stacked",
  "parent_id": "echarts_bar_basic",
  "description": "堆叠柱状图，从基础柱状图派生",
  "chart_type": "bar",
  "tags": ["bar", "stacked", "comparison"],
  "created_at": "2026-05-28",
  "use_count": 3
}
```

**`library/manager.py`** exposes:
- `find_best_match(task) → (component_id | None, score)`
- `load_component(component_id) → str`
- `save_component(component_id, code, metadata)`
- `list_components() → list[dict]`

---

## Project Structure

```
tohtml/
  pyproject.toml
  .env.example            # OPENAI_API_KEY=
  src/
    tohtml/
      __main__.py         # CLI entry (typer)
      api.py              # FastAPI app
      graph.py            # LangGraph graph definition
      agents/
        analyzer.py
        planner.py
        component_agent.py
        assembler.py
      library/
        manager.py
      component_library/
        index.json
        components/       # initially empty, grows with use
  tests/
    test_analyzer.py
    test_library.py
    test_pipeline.py
```

---

## CLI Interface

```bash
# Run pipeline on a file
tohtml run data.json

# Run pipeline on inline text
tohtml run "month,sales\nJan,1200\nFeb,1500"

# Specify output path
tohtml run data.json --output result.html

# Component library management
tohtml library list
tohtml library show <component_id>
```

Built with **Typer**.

---

## API Interface

**`POST /analyze`**
```json
// Request
{ "data": "...", "format": "text" }

// Response
{
  "html": "<html>...",
  "components_used": ["echarts_bar_basic"],
  "components_created": ["echarts_pie_donut"]
}
```

**`GET /library`** — list all components
**`GET /library/{id}`** — get component detail + source code

---

## Dependencies (pyproject.toml)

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
  "uvicorn>=0.30",
  "typer>=0.12",
  "python-dotenv>=1.0",
]
```

---

## Error Handling

- **Analyzer fails to parse** → return structured error with raw input echoed back
- **Planner produces 0 tasks** → fall back to single "raw data table" component
- **Component Agent GPT call fails** → retry once, then skip component and log warning
- **All components fail** → Assembler outputs minimal HTML with error message

---

## Non-Goals (out of scope)

- Streaming / real-time updates
- Multi-user sessions or auth
- Embedding-based semantic search for component matching (simple tag matching is sufficient)
- Chart interactivity beyond ECharts defaults
