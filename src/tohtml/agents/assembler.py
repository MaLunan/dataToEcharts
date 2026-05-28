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
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; padding: 16px; }}
    h1 {{ text-align: center; margin-bottom: 8px; color: #333; font-size: 20px; line-height: 1.5; word-break: break-all; }}
    .generated-at {{ text-align: center; color: #999; font-size: 12px; margin-bottom: 20px; }}
    .grid {{ display: grid; grid-template-columns: repeat(12, 1fr); gap: 12px; }}
    .col-full {{ grid-column: span 12; background: #fff; border-radius: 8px; padding: 16px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
    .col-half {{ grid-column: span 6; background: #fff; border-radius: 8px; padding: 16px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
    .card-header {{ margin-bottom: 8px; }}
    .chart-title {{ font-size: 14px; font-weight: 600; color: #444; }}
    .insight-box {{ margin-bottom: 10px; padding: 10px 12px; background: #f0f6ff; border-left: 3px solid #4a90e2; border-radius: 0 4px 4px 0; font-size: 13px; color: #555; line-height: 1.7; }}
    @media (max-width: 768px) {{
      body {{ padding: 10px; }}
      h1 {{ font-size: 16px; }}
      .grid {{ gap: 8px; }}
      .col-half {{ grid-column: span 12; }}
      .col-full > div[style], .col-half > div[style] {{ height: 280px !important; }}
    }}
    @media (max-width: 480px) {{
      .col-full > div[style], .col-half > div[style] {{ height: 240px !important; }}
    }}
  </style>
</head>
<body>
  <h1>{title}</h1>
  <p class="generated-at">Generated at {generated_at}</p>
  <div class="grid">
{grid_items}
  </div>
  <script>
    function resizeAllCharts() {{
      document.querySelectorAll('[_echarts_instance_]').forEach(function(el) {{
        var chart = echarts.getInstanceByDom(el);
        if (chart) chart.resize();
      }});
    }}
    window.addEventListener('resize', resizeAllCharts);
    window.addEventListener('load', function() {{ setTimeout(resizeAllCharts, 100); }});
  </script>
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
        insight = task.get("insight", "").strip()
        insight_box = f'<div class="insight-box">{insight}</div>' if insight else ""
        grid_items.append(
            f'    <div class="{col_class}">'
            f'<div class="card-header"><p class="chart-title">{chart_title}</p></div>'
            f"{insight_box}"
            f"{snippet}"
            f"</div>"
        )

    raw_summary = state.get("analysis", {}).get("data_summary", "数据可视化报告")
    title = raw_summary

    final_html = _HTML_TEMPLATE.format(
        title=title,
        echarts_cdn=_ECHARTS_CDN,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        grid_items="\n".join(grid_items),
    )
    return {"final_html": final_html}
