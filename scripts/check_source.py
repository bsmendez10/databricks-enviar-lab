"""Check syntax without executing test modules or Databricks notebook cells."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    for folder in ("scripts", "tests"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            compile(path.read_bytes(), str(path.relative_to(ROOT)), "exec")

    notebooks = sorted((ROOT / "src").glob("*.ipynb"))
    for path in notebooks:
        notebook = json.loads(path.read_text(encoding="utf-8"))
        for index, cell in enumerate(notebook["cells"], start=1):
            if cell["cell_type"] != "code":
                continue
            location = f"{path.relative_to(ROOT)} cell {index}"
            if cell["outputs"] or cell["execution_count"] is not None:
                raise SystemExit(f"{location}: clear saved outputs and execution counts")
            compile("".join(cell["source"]), location, "exec")

    print(f"Python syntax and saved-output checks passed for {len(notebooks)} notebooks.")


if __name__ == "__main__":
    main()
