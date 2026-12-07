from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
TARGETS = ("dev", "test", "prod")
JOB_FILE = ROOT / "resources" / "job_enviar_medallion.job.yml"


@pytest.fixture(scope="module")
def bundle():
    return yaml.safe_load((ROOT / "databricks.yml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def job():
    document = yaml.safe_load(JOB_FILE.read_text(encoding="utf-8"))
    return document["resources"]["jobs"]["job_enviar_medallion"]


def test_bundle_has_exact_targets_and_shared_notebooks(bundle, job):
    assert set(bundle["targets"]) == set(TARGETS)
    assert any(JOB_FILE in ROOT.glob(pattern) for pattern in bundle["include"])
    notebooks = {
        (JOB_FILE.parent / task["notebook_task"]["notebook_path"]).resolve()
        for task in job["tasks"] if "notebook_task" in task
    }
    assert len(notebooks) == 4
    assert notebooks == set((ROOT / "src").glob("nb_prod_*.ipynb"))
    for target in TARGETS:
        assert not bundle["targets"][target].get("resources")


@pytest.mark.parametrize("target", TARGETS)
def test_target_configuration(target, bundle, job):
    config = bundle["targets"][target]
    values = {
        name: config.get("variables", {}).get(name, definition["default"])
        for name, definition in bundle["variables"].items()
    }

    def resolve(value):
        for name, setting in values.items():
            value = value.replace("${var." + name + "}", setting)
        value = value.replace("${bundle.target}", target)
        assert "${" not in value, value
        return value

    parameters = {parameter["name"]: parameter["default"] for parameter in job["parameters"]}
    assert resolve(parameters["catalog_name"]) == f"enviar_lab_{target}"
    assert resolve(parameters["environment"]) == target
    assert resolve(job["name"]) == f"job_enviar_medallion_{target}"

    bronze = next(task for task in job["tasks"] if task["task_key"] == "task_bronze_validation")
    bronze_path = resolve(bronze["notebook_task"]["base_parameters"]["bronze_path"])
    uri = urlsplit(bronze_path)
    assert uri.scheme == "abfss"
    assert uri.netloc
    assert uri.path == f"/environments/{target}/vehicles/"
    assert len(job["triggers"]) == 2
    assert all(trigger["pause_status"] == "PAUSED" for trigger in job["triggers"])
    assert sum("schedule" in trigger for trigger in job["triggers"]) == 1
    arrivals = [trigger["file_arrival"] for trigger in job["triggers"] if "file_arrival" in trigger]
    assert len(arrivals) == 1
    assert resolve(arrivals[0]["url"]) == bronze_path

    workspace = bundle["workspace"] | config.get("workspace", {})
    assert workspace["host"] == bundle["workspace"]["host"]
    root = workspace["root_path"].replace("${bundle.name}", bundle["bundle"]["name"])
    root = resolve(root.replace("${workspace.current_user.userName}", "test-identity"))
    assert PurePosixPath(root) == PurePosixPath(
        "/Workspace/Users/test-identity/.bundle", bundle["bundle"]["name"], target
    )
