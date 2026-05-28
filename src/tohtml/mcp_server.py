import json

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP, Context

load_dotenv()

from .graph import run_pipeline_async
from .library.manager import ComponentLibrary

mcp = FastMCP(
    "toHtml",
    instructions="将文本或 JSON 数据转换为可交互的 ECharts HTML 可视化报告。",
)


class MCPSamplingLLM:
    """LLM backend that delegates to the MCP client's own model via ctx.sample()."""

    def __init__(self, ctx: Context) -> None:
        self._ctx = ctx

    async def __call__(
        self,
        messages: list[dict],
        *,
        system: str | None = None,
    ) -> str:
        from mcp.types import SamplingMessage, TextContent

        sampling_msgs = [
            SamplingMessage(
                role=m["role"],
                content=TextContent(type="text", text=m["content"]),
            )
            for m in messages
            if m.get("role") in ("user", "assistant")
        ]
        result = await self._ctx.sample(
            messages=sampling_msgs,
            system_prompt=system,
            max_tokens=8192,
        )
        return result.text


@mcp.tool()
async def generate_visualization(data: str, ctx: Context) -> str:
    """将文本或 JSON 数据转换为完整的 ECharts HTML 可视化报告。

    支持任意格式的输入数据，例如 CSV、JSON、Markdown 表格或自然语言描述的数据。
    返回一个完整的 HTML 字符串，可直接保存为 .html 文件在浏览器中预览。
    使用调用方自己的大模型（无需配置 OpenAI API Key）。
    """
    llm = MCPSamplingLLM(ctx)
    result = await run_pipeline_async(data, llm)
    return result["final_html"]


@mcp.tool()
def list_components() -> str:
    """列出组件库中所有已保存的图表组件。

    返回组件 ID、图表类型、使用次数和描述的 JSON 列表。
    """
    lib = ComponentLibrary()
    return json.dumps(lib.list_components(), ensure_ascii=False, indent=2)


@mcp.tool()
def get_component(component_id: str) -> str:
    """获取指定组件的 HTML 源码。

    参数：
        component_id: 组件 ID，可通过 list_components 获取。
    """
    lib = ComponentLibrary()
    meta = lib.get_component_meta(component_id)
    if meta is None:
        return f"组件 '{component_id}' 不存在。"
    code = lib.load_component(component_id)
    return json.dumps({"meta": meta, "html": code}, ensure_ascii=False, indent=2)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
