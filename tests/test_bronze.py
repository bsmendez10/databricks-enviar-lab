from types import SimpleNamespace
from unittest.mock import Mock

import pytest


NOTEBOOK = "nb_prod_bronze_vehicles"
COLUMNS = ["VehicleID", "Plate", "Brand", "ModelYear", "Color", "LastChangeLSN"]


@pytest.fixture
def bronze(run_notebook_cell):
    def validate(columns, row_count):
        table = Mock(columns=columns)
        table.count.return_value = row_count
        spark = Mock()
        spark.table.return_value = table
        task_values = Mock()
        namespace = {
            "catalog_name": "synthetic",
            "spark": spark,
            "dbutils": SimpleNamespace(jobs=SimpleNamespace(taskValues=task_values)),
        }
        run_notebook_cell(NOTEBOOK, 'bronze_table = f"{catalog_name}.bronze.vehicles_raw"', namespace)
        run_notebook_cell(NOTEBOOK, "df_bronze = spark.table(bronze_table)", namespace)
        run_notebook_cell(NOTEBOOK, "# Publish task output", namespace)
        spark.table.assert_called_once_with("synthetic.bronze.vehicles_raw")
        return task_values

    return validate


def test_valid_snapshot_publishes_row_count(bronze):
    bronze(COLUMNS, 2).set.assert_called_once_with(key="bronze_row_count", value=2)


@pytest.mark.parametrize("missing", COLUMNS)
def test_missing_required_column_fails(bronze, missing):
    with pytest.raises(ValueError, match=rf"Missing source columns: \['{missing}'\]"):
        bronze([column for column in COLUMNS if column != missing], 2)


def test_empty_snapshot_fails(bronze):
    with pytest.raises(ValueError, match="Empty Bronze snapshot"):
        bronze(COLUMNS, 0)
