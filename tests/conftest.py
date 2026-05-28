import pytest
from pathlib import Path
from tohtml.library.manager import ComponentLibrary


@pytest.fixture
def tmp_library(tmp_path):
    """A ComponentLibrary backed by a temporary directory."""
    return ComponentLibrary(library_dir=tmp_path / "component_library")
