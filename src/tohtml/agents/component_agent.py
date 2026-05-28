import datetime
import json
import re
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import OPENAI_BASE_URL, OPENAI_MODEL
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

ECharts quality rules (MUST follow):
- Always set tooltip: { trigger: 'axis', confine: true } to keep tooltip inside the chart
- Always set grid: { containLabel: true, left: '5%', right: '5%', top: '12%', bottom: '12%' }
- For category axes with more than 6 items, set axisLabel: { rotate: 45, overflow: 'truncate', width: 80 }
- For pie/scatter charts use tooltip: { trigger: 'item', confine: true }
- Never use absolute pixel positions for labels that may overflow

Format (MUST use this exact initialization pattern):
<div id="{task_id}" style="width:100%;height:400px;"></div>
<script>
(function() {
  function init_{task_id}() {
    var el = document.getElementById('{task_id}');
    if (!el) return;
    try {
      var {task_id} = echarts.init(el);
      {task_id}.setOption({ ... });
    } catch(e) {
      el.style.display = 'flex';
      el.style.alignItems = 'center';
      el.style.justifyContent = 'center';
      el.style.color = '#f00';
      el.style.fontSize = '13px';
      el.innerText = '图表渲染失败: ' + e.message;
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() { setTimeout(init_{task_id}, 0); });
  } else {
    setTimeout(init_{task_id}, 0);
  }
})();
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
- Output ONLY the modified HTML snippet (no markdown, no full page)

ECharts quality rules (MUST follow):
- Always set tooltip: {{ trigger: 'axis', confine: true }} to keep tooltip inside the chart
- Always set grid: {{ containLabel: true, left: '5%', right: '5%', top: '12%', bottom: '12%' }}
- For category axes with more than 6 items, set axisLabel: {{ rotate: 45, overflow: 'truncate', width: 80 }}
- Wrap initialization in the deferred IIFE pattern (same as generate format) to avoid blank charts due to CSS layout timing"""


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

    best_id, score = lib.find_best_match(task)
    task_id = task["task_id"]

    if best_id and score >= 0.9:
        # Exact match — reuse, swap id references using the actual old id
        code = lib.load_component(best_id)
        # Extract the actual id used in the snippet (may differ from best_id)
        id_match = re.search(r'<div id="([^"]*)"', code)
        old_div_id = id_match.group(1) if id_match else ""
        if old_div_id:
            code = code.replace(f'id="{old_div_id}"', f'id="{task_id}"', 1)
            code = code.replace(f"const {old_div_id} = echarts", f"const {task_id} = echarts")
            code = code.replace(f"{old_div_id}.setOption", f"{task_id}.setOption")
            code = code.replace(f"getElementById('{old_div_id}')", f"getElementById('{task_id}')")
        lib.increment_use(best_id)
        return code, "reused", best_id

    elif best_id and score >= 0.5:
        # Similar match — derive/adapt via LLM
        llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0, base_url=OPENAI_BASE_URL)
        existing_code = lib.load_component(best_id)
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
        llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0, base_url=OPENAI_BASE_URL)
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
