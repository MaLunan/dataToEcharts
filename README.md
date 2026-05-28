# toHtml

多智能体数据可视化管道：将文本或 JSON 数据自动转换为可预览的 ECharts HTML 报告。

## 安装

```bash
# 安装依赖
uv sync
```

## 配置

复制 `.env.example` 并填写 API Key：

```bash
cp .env.example .env
```

`.env` 配置项：

| 变量 | 必填 | 说明 |
|------|------|------|
| `OPENAI_API_KEY` | 是 | OpenAI API Key |
| `TOHTML_MODEL` | 否 | 使用的模型（默认 `gpt-4o`） |
| `TOHTML_BASE_URL` | 否 | 自定义 API 端点，兼容 DeepSeek、Ollama 等 |

示例（使用 DeepSeek）：

```env
OPENAI_API_KEY=sk-xxx
TOHTML_BASE_URL=https://api.deepseek.com/v1
TOHTML_MODEL=deepseek-chat
```

## CLI 启动

```bash
# 分析文件并输出 HTML
uv run tohtml run data.json

# 分析文件，指定输出路径
uv run tohtml run data.json --output report.html

# 直接传入文本数据
uv run tohtml run --text "月份,销售额\n1月,100\n2月,150\n3月,200"

# 查看组件库列表
uv run tohtml library list

# 查看某个组件详情
uv run tohtml library show <component_id>
```

## API 服务启动

```bash
uv run uvicorn tohtml.api:app --reload
```

服务默认运行在 `http://localhost:8000`。

**接口：**

- `POST /analyze` — 分析数据并返回 HTML
- `GET /library` — 获取组件库列表
- `GET /library/{id}` — 获取指定组件内容

**示例：**

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"data": "月份,销售额\n1月,100\n2月,150"}'
```

## MCP Server（供 AI 工具调用）

toHtml 实现了 [Model Context Protocol](https://modelcontextprotocol.io)，任何支持 MCP 的客户端（Claude Desktop、Cursor、Cline 等）都可以直接调用。

### 启动 MCP Server

```bash
uv run tohtml-mcp
```

默认通过 **stdio** 传输（标准 MCP 本地模式）。

### 接入 Claude Desktop

编辑 `~/Library/Application Support/Claude/claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "tohtml": {
      "command": "uv",
      "args": ["--directory", "/path/to/toHtml", "run", "tohtml-mcp"],
      "env": {
        "OPENAI_API_KEY": "sk-xxx",
        "TOHTML_MODEL": "gpt-4o"
      }
    }
  }
}
```

重启 Claude Desktop 后，即可对 Claude 说：
> "把这份数据生成可视化 HTML"

### 暴露的工具

| 工具 | 说明 |
|------|------|
| `generate_visualization(data)` | 输入任意数据，返回完整 HTML 字符串 |
| `list_components()` | 列出组件库中所有图表组件 |
| `get_component(component_id)` | 获取指定组件的元信息和 HTML 源码 |

## 运行测试

```bash
uv run pytest -v
```

## 项目结构

```
src/tohtml/
├── agents/          # 各智能体（分析、规划、组件生成、组装）
├── library/         # 组件库（自动复用 / 派生 / 新生成）
├── api.py           # FastAPI 服务
├── mcp_server.py    # MCP Server
├── __main__.py      # CLI 入口
├── graph.py         # LangGraph 管道
├── state.py         # 流水线状态定义
└── config.py        # 环境变量配置
```
