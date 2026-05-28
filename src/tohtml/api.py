from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .graph import run_pipeline_async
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
async def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    result = await run_pipeline_async(request.data)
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
