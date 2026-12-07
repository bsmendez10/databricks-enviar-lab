import json
from pathlib import Path

import pytest


@pytest.fixture
def run_notebook_cell():
    def run(notebook, marker, namespace):
        path = Path(__file__).resolve().parents[1] / "src" / f"{notebook}.ipynb"
        cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
        code = ["".join(cell["source"]) for cell in cells if cell["cell_type"] == "code"]
        matches = [source for source in code if marker in source.splitlines()]
        assert len(matches) == 1, f"Expected one cell matching {marker!r} in {path.name}"
        exec(compile(matches[0], f"{path}::{marker}", "exec"), namespace)

    return run
