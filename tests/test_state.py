import operator
from typing import get_args, Annotated
from tohtml.state import PipelineState


def test_pipeline_state_has_required_fields():
    hints = PipelineState.__annotations__
    assert "raw_input" in hints
    assert "input_type" in hints
    assert "analysis" in hints
    assert "tasks" in hints
    assert "components" in hints
    assert "components_used" in hints
    assert "components_created" in hints
    assert "final_html" in hints


def test_components_uses_operator_add_reducer():
    """components, components_used, components_created must use operator.add for LangGraph fanin."""
    hints = PipelineState.__annotations__
    for field in ("components", "components_used", "components_created"):
        annotation = hints[field]
        args = get_args(annotation)
        assert args[1] is operator.add, f"{field} must use operator.add reducer"
