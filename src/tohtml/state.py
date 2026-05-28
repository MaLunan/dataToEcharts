import operator
from typing import Annotated, TypedDict


class PipelineState(TypedDict):
    raw_input: str                                      # set at entry point
    input_type: str                                     # "text"|"json" — set by Analyzer
    analysis: dict                                      # Analyzer output
    tasks: list[dict]                                   # Planner output
    components: Annotated[list[str], operator.add]      # fanin: HTML snippets
    components_used: Annotated[list[str], operator.add] # fanin: reused component ids
    components_created: Annotated[list[str], operator.add]  # fanin: new component ids
    final_html: str                                     # Assembler output
