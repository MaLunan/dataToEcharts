---
name: data-to-echarts
description: Use when asked to convert data (text, Markdown tables, JSON) into an interactive HTML visualization with ECharts charts.
---

# 数据转 ECharts HTML 可视化

将任意数据（文本、Markdown 表格、JSON）转换为自包含的、移动端友好的 ECharts HTML 可视化页面。

## 执行流程

按以下 4 个阶段顺序执行：

### 第一阶段 — 分析数据

读取输入，识别：
- 数据字段与类型（数值型 / 分类型 / 时间型）
- 值得可视化的核心指标与对比关系
- 推荐图表类型：`bar | line | pie | scatter | heatmap`

### 第二阶段 — 规划图表

为每张图表确定：
- `chart_type`、`title`、x 轴字段、y 轴字段
- `layout`：`"full"`（占满整行）或 `"half"`（左右各半）
- `insight`：面向业务人员的一句话核心发现（中文简洁表述）
- 要嵌入的实际数据切片

目标 4–8 张图表，宁少勿滥，优先高价值图表。

### 第三阶段 — 生成图表片段

每张图表输出一个**独立 snippet**（不是完整 HTML 页面）：

```html
<div id="chart_001" style="width:100%;height:400px;"></div>
<script>
(function() {
  function init_chart_001() {
    var el = document.getElementById('chart_001');
    if (!el) return;
    try {
      var chart = echarts.init(el);
      chart.setOption({
        title: { text: '图表标题', left: 'center', top: 4, textStyle: { fontSize: 13, fontWeight: 'bold' } },
        legend: { top: 26, type: 'scroll', textStyle: { fontSize: 11 } },
        tooltip: { trigger: 'axis', confine: true },
        grid: { top: 65, bottom: 50, left: '3%', right: '4%', containLabel: true },
        xAxis: { type: 'category', data: [...], axisLabel: { fontSize: 11 } },
        yAxis: { type: 'value', axisLabel: { fontSize: 11 } },
        series: [{ type: 'bar', data: [...], label: { show: true, fontSize: 10 } }],
        media: [{
          query: { maxWidth: 480 },
          option: {
            legend: { top: 22, textStyle: { fontSize: 10 } },
            grid: { top: 55, bottom: 55 },
            xAxis: { axisLabel: { fontSize: 9, rotate: 60, overflow: 'truncate', width: 40 } },
            yAxis: { axisLabel: { fontSize: 9 } },
            series: [{ label: { show: false } }]
          }
        }]
      });
    } catch(e) {
      el.textContent = '图表加载失败';
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() { requestAnimationFrame(init_chart_001); });
  } else {
    requestAnimationFrame(init_chart_001);
  }
})();
</script>
```

### 第四阶段 — 组装完整页面

将所有 snippet 放入完整 HTML 页面：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>数据可视化</title>
  <script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: -apple-system, sans-serif; background: #f5f5f5; padding: 16px; }
    h1 { font-size: 18px; color: #333; margin-bottom: 16px; text-align: center; }
    .insight { font-size: 13px; color: #666; margin: 6px 0 12px; text-align: center; }
    .grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
    .card { background: #fff; border-radius: 8px; padding: 8px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }
    .card.full { grid-column: 1 / -1; }
    @media (max-width: 640px) { .grid { grid-template-columns: 1fr; } .card { grid-column: 1; } }
  </style>
</head>
<body>
  <h1>数据可视化报告</h1>
  <div class="grid">
    <!-- full 布局示例 -->
    <div class="card full">
      <p class="insight">核心发现一句话</p>
      <!-- snippet 放这里 -->
    </div>
    <!-- half 布局示例 -->
    <div class="card">
      <p class="insight">核心发现一句话</p>
      <!-- snippet 放这里 -->
    </div>
  </div>
</body>
</html>
```

## 布局规则

| 条件 | 规则 |
|------|------|
| x 轴分类 > 6 个 | `axisLabel: { rotate: 45, interval: 0, overflow: 'truncate', width: 60 }` |
| x 轴分类 > 12 个 | `rotate: 60, width: 50, fontSize: 9` |
| 系列数据点 > 10 个 | `label: { show: false }` 避免拥挤 |
| pie / scatter 图 | 无需 `grid`；tooltip 改用 `trigger: 'item'` |
| bar / line 图 | 必须包含 `grid` 配置块 |
| 所有图表 | tooltip 必须加 `confine: true` |

## 输出

将完整 HTML 写入文件（默认 `output.html`），如用户指定路径则使用指定路径。完成后告知输出文件路径。
