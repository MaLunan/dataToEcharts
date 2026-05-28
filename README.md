# toHtml

多智能体数据可视化管道：将文本或 JSON 数据自动转换为可预览的 ECharts HTML 报告。

## 整体链路

当前整理链路（toHtml Pipeline）                                                                                                                             
                                                                                                                                                              
  原始输入 (文本/JSON/Markdown)                                                                                                                               
          ↓                                                                                                                                                   
  [1] Analyzer        — 理解数据结构、类型、关键指标                                                                                                          
          ↓                                                                                                                                                   
  [2] Planner         — 规划需要生成哪些图表（tasks[]）                                                                                                       
          ↓                                                                                                                                                   
  [3] Component Agents — 并发（asyncio.gather）为每个 task 生成 ECharts HTML 片段                                                                             
      │                                                                                                                                                       
      ├── 相似度 ≥ 0.9  → 直接复用组件库已有 snippet                                                                                                          
      ├── 0.5 ~ 0.9    → 以已有组件为基础，LLM 改写适配                                                                                                       
      └── < 0.5        → 从零生成，生成后 LLM 自动校验（最多 2 次修复）                                                                                       
          ↓                                                                                                                                                   
  [4] Assembler        — 将所有 snippet 拼成完整 HTML 页面（ECharts CDN）                                                                                     
          ↓                                                                                                                                                   
  输出 output.html                                                                                                                                            
                                                                                                                                                              
  入口方式：                                                                                                                                                  
                                                                                                                                                              
  ┌────────────┬───────────────────────────────────────────────────┐                                                                                          
  │    方式    │                       调用                        │                                                                                        
  ├────────────┼───────────────────────────────────────────────────┤                                                                                          
  │ CLI        │ uv run python -m tohtml run <file> -o out.html    │                                                                                        
  ├────────────┼───────────────────────────────────────────────────┤
  │ FastAPI    │ POST /generate                                    │                                                                                          
  ├────────────┼───────────────────────────────────────────────────┤                                                                                          
  │ MCP Server │ generate_visualization tool（用调用方自己的模型） │                                                                                          
  └────────────┴───────────────────────────────────────────────────┘                                                                                          
                                                                                                                                                            
  组件库自演化： 每次新生成的组件会自动写入 component_library/，下次遇到相似任务可以直接复用，不再消耗 LLM 调用。                                             
                                                                                                                                                            
  LLM 抽象： LLMCallable 协议，CLI/API 默认用 OpenAILLM（GPT-4o），MCP 用 MCPSamplingLLM（不需要 API Key）。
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

`generate_visualization` 工具使用 **调用方自己的大模型**（MCP Sampling），无需配置 OpenAI API Key。

编辑 `~/Library/Application Support/Claude/claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "tohtml": {
      "command": "uv",
      "args": ["--directory", "/path/to/toHtml", "run", "tohtml-mcp"]
    }
  }
}
```

> 将 `/path/to/toHtml` 替换为项目实际路径，例如 `/Users/malunan/Desktop/code/toHtml`。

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
├── graph.py         # 异步管道（asyncio.gather 并行生成）
├── llm.py           # LLM 抽象层（OpenAILLM / MCPSamplingLLM）
├── state.py         # 流水线状态定义
└── config.py        # 环境变量配置
```

## skill使用方法

toHtml 已集成为 Claude Code Superpowers Skill，可在任意 Claude Code 会话中直接调用。

### 注册 Skill

将 /skills/data-to-echarts 扔给claude code, 帮我装一下这个skill

### 调用方式

在 Claude Code 会话中，直接描述你的数据需求：

```
把这份销售数据生成可视化 HTML
```
### 输出示例

以下是 toHtml 生成的真实输出示例（周简报数据可视化）：

👉 [file/output.html](file/output.html)

所有图表均响应式适配移动端，使用 ECharts CDN，无需本地依赖。