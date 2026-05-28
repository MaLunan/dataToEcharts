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
