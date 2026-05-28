import datetime
import json
import re
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import OPENAI_BASE_URL, OPENAI_MODEL
from ..library.manager import ComponentLibrary

_library = ComponentLibrary()

_GENERATE_SYSTEM = """\
You are an ECharts expert. Generate a self-contained, mobile-friendly HTML snippet for a chart.

Output rules:
- Output ONLY the HTML snippet (no full HTML page, no markdown)
- Div id must match the task_id provided
- Style: width:100%;height:400px
- Call echarts.init() — ECharts CDN is already loaded on the page
- Inject the actual data values provided

Layout rules (MUST follow — prevents overlap on mobile):
- title: { left: 'center', top: 4, textStyle: { fontSize: 13, fontWeight: 'bold' } }
- legend: { top: 26, type: 'scroll', textStyle: { fontSize: 11 } }
- grid (bar/line): { top: 65, bottom: 50, left: '3%', right: '4%', containLabel: true }
- tooltip: { trigger: 'axis', confine: true }
- For pie/scatter: tooltip: { trigger: 'item', confine: true }, no grid needed

Axis label rules (prevents crowding):
- Always set axisLabel: { fontSize: 11 } on both axes
- When x-axis has MORE than 6 categories: axisLabel: { rotate: 45, interval: 0, overflow: 'truncate', width: 60, fontSize: 10 }
- When x-axis has MORE than 12 categories: axisLabel: { rotate: 60, interval: 0, overflow: 'truncate', width: 50, fontSize: 9 }
- Never show more label ticks than there are bars/points

Series label rules:
- Bar/line data labels: label: { show: true, fontSize: 10 }
- When series has MORE than 10 data points, set label: { show: false } to avoid crowding
- Pie labels: label: { fontSize: 11, overflow: 'truncate' }

Mobile responsive (MUST include this media block in setOption):
media: [{
  query: { maxWidth: 480 },
  option: {
    legend: { top: 22, itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 10 } },
    grid: { top: 55, bottom: 55 },
    xAxis: { axisLabel: { fontSize: 9, rotate: 60, overflow: 'truncate', width: 40 } },
    yAxis: { axisLabel: { fontSize: 9 } },
    series: [{ label: { show: false } }]
  }
}]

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

_VALIDATE_PROMPT = """\
You are an ECharts code reviewer. Check this HTML snippet for problems.

Task description: {description}
Chart type: {chart_type}
Data provided: {data_slice}

Snippet to review:
{snippet}

Check for:
1. Empty data arrays in series (e.g. data: [] with no values)
2. JavaScript errors: undefined variables, wrong method calls, syntax issues
3. ECharts API misuse or incompatible options for the chart type
4. Chart type does not match task description
5. Code appears truncated or incomplete
6. echarts.init() not wrapped in deferred function (setTimeout / DOMContentLoaded)
7. Title or legend overlapping with grid (grid.top should be >= 60 when title and legend both exist)
8. X-axis labels likely to overflow or overlap (missing rotate/overflow settings for > 6 categories)
9. Series data labels shown on dense charts (> 10 data points) causing crowding
10. Missing media block for mobile responsiveness

Respond with JSON only, no markdown:
{{"valid": true, "issues": [], "fixed_code": null}}

If issues found and fixable:
{{"valid": false, "issues": ["issue description"], "fixed_code": "<complete fixed HTML snippet>"}}

If issues found but not fixable:
{{"valid": false, "issues": ["issue description"], "fixed_code": null}}"""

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

Layout and mobile rules (MUST apply):
- title: {{ left: 'center', top: 4, textStyle: {{ fontSize: 13 }} }}
- legend: {{ top: 26, type: 'scroll', textStyle: {{ fontSize: 11 }} }}
- grid: {{ top: 65, bottom: 50, left: '3%', right: '4%', containLabel: true }}
- tooltip: {{ trigger: 'axis', confine: true }}
- When x-axis has MORE than 6 categories: axisLabel: {{ rotate: 45, interval: 0, overflow: 'truncate', width: 60, fontSize: 10 }}
- When series has MORE than 10 data points: label: {{ show: false }}
- Include media block: media: [{{ query: {{ maxWidth: 480 }}, option: {{ legend: {{ top: 22, textStyle: {{ fontSize: 10 }} }}, grid: {{ top: 55, bottom: 55 }}, xAxis: {{ axisLabel: {{ fontSize: 9, rotate: 60, overflow: 'truncate', width: 40 }} }}, yAxis: {{ axisLabel: {{ fontSize: 9 }} }}, series: [{{ label: {{ show: false }} }}] }} }}]
- Wrap initialization in the deferred IIFE pattern to avoid blank charts due to CSS layout timing"""


def _validate_and_fix(code: str, task: dict, llm, max_attempts: int = 2) -> tuple[str, list[str]]:
    """Ask the LLM to review and optionally fix the generated snippet. Returns (code, issues)."""
    for _ in range(max_attempts):
        prompt = _VALIDATE_PROMPT.format(
            description=task.get("description", ""),
            chart_type=task.get("chart_type", ""),
            data_slice=json.dumps(task.get("data_slice", {}), ensure_ascii=False)[:800],
            snippet=code,
        )
        response = llm.invoke([HumanMessage(content=prompt)])
        content = _strip_markdown(response.content)
        try:
            result = json.loads(content)
        except (json.JSONDecodeError, ValueError):
            return code, []  # non-JSON response — skip validation

        if result.get("valid", True):
            return code, []

        issues: list[str] = result.get("issues", [])
        fixed: str | None = result.get("fixed_code")
        if fixed:
            code = fixed  # retry validation with fixed code
        else:
            return code, issues  # unfixable

    return code, []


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
) -> tuple[str, str, str, list[str]]:
    """
    Returns (snippet, action, component_id, issues).
    action: "reused" | "derived" | "generated"
    issues: list of validation problems found (empty if all good)
    """
    lib = library if library is not None else _library

    best_id, score = lib.find_best_match(task)
    task_id = task["task_id"]

    if best_id and score >= 0.9:
        # Exact match — reuse, swap id references using the actual old id
        code = lib.load_component(best_id)
        id_match = re.search(r'<div id="([^"]*)"', code)
        old_div_id = id_match.group(1) if id_match else ""
        if old_div_id:
            code = code.replace(f'id="{old_div_id}"', f'id="{task_id}"', 1)
            code = code.replace(f"const {old_div_id} = echarts", f"const {task_id} = echarts")
            code = code.replace(f"{old_div_id}.setOption", f"{task_id}.setOption")
            code = code.replace(f"getElementById('{old_div_id}')", f"getElementById('{task_id}')")
        lib.increment_use(best_id)
        return code, "reused", best_id, []

    elif best_id and score >= 0.5:
        # Similar match — derive/adapt via LLM, then validate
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
        code, issues = _validate_and_fix(code, task, llm)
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
        return code, "derived", new_id, issues

    else:
        # No match — generate from scratch, then validate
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
        code, issues = _validate_and_fix(code, task, llm)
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
        return code, "generated", new_id, issues
