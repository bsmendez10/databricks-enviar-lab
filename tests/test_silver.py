from types import SimpleNamespace

import pytest
from pyspark.errors import AnalysisException
from pyspark.sql import SparkSession, functions as F


NOTEBOOK = "nb_prod_silver_vehicles"
INPUT_CELL = "from pyspark.sql import functions as F"
RULES_CELL = "def validate_vehicles(df):"
SCHEMA = (
    ("VehicleID", "int"),
    ("Plate", "string"),
    ("Brand", "string"),
    ("ModelYear", "int"),
    ("Color", "string"),
    ("LastChangeLSN", "string"),
)
VALID = (1, "SYN-001", "Synthetic", 2020, "Blue", "lsn-1")


@pytest.fixture(scope="module")
def spark(tmp_path_factory):
    warehouse = tmp_path_factory.mktemp("warehouse")
    session = (
        SparkSession.builder.master("local[2]")
        .appName("enviar-validation-tests")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.sql.warehouse.dir", warehouse.as_uri())
        .getOrCreate()
    )
    try:
        assert session.sparkContext.master == "local[2]"
        yield session
    finally:
        session.stop()


def vehicle_frame(spark, rows):
    # Build Spark SQL literals so these JVM-only rules need no Python workers.
    if not rows:
        return spark.range(0).select(
            *(F.lit(None).cast(data_type).alias(name) for name, data_type in SCHEMA)
        )
    records = [
        F.struct(
            *(F.lit(value).cast(data_type).alias(name)
              for (name, data_type), value in zip(SCHEMA, row, strict=True))
        )
        for row in rows
    ]
    return spark.range(1).select(F.explode(F.array(*records)).alias("vehicle")).select("vehicle.*")


def run_input_cell(run_notebook_cell, frame):
    namespace = {"catalog_name": "synthetic", "spark": SimpleNamespace(table=lambda _: frame)}
    run_notebook_cell(NOTEBOOK, INPUT_CELL, namespace)
    return namespace


@pytest.fixture
def quality_results(spark, run_notebook_cell):
    def validate(frame):
        namespace = run_input_cell(run_notebook_cell, frame)
        run_notebook_cell(NOTEBOOK, RULES_CELL, namespace)
        return namespace["validate_vehicles"](namespace["df_bronze"])

    return validate


def test_required_fields_plate_and_year_boundaries(spark, quality_results):
    frame = vehicle_frame(
        spark,
        [
            VALID,
            (2, "SYN-002", "Synthetic", 1900, "Blue", None),
            (3, "SYN-003", "Synthetic", 0, "Blue", "lsn-3"),
            (4, "SYN-004", "Synthetic", 0, "Blue", "lsn-4"),
            (5, "SYN-005", "Synthetic", 1899, "Blue", "lsn-5"),
            (6, "   ", "Synthetic", 2020, "Blue", "lsn-6"),
            (7, None, "Synthetic", 2020, "Blue", "lsn-7"),
            (8, "SYN-008", None, 2020, "Blue", "lsn-8"),
            (9, "SYN-009", "Synthetic", None, "Blue", "lsn-9"),
            (10, "SYN-010", "Synthetic", 2020, None, "lsn-10"),
            (None, "SYN-011", "Synthetic", 2020, "Blue", "lsn-11"),
        ],
    ).withColumn(
        "ModelYear",
        F.when(F.col("VehicleID") == 3, F.year(F.current_date()) + 1)
        .when(F.col("VehicleID") == 4, F.year(F.current_date()) + 2)
        .otherwise(F.col("ModelYear")),
    )
    rows = quality_results(frame).select("VehicleID", "PassedQualityGate").collect()
    assert {row.VehicleID: row.PassedQualityGate for row in rows} == {
        1: True, 2: True, 3: True, 4: False, 5: False, 6: False,
        7: False, 8: False, 9: False, 10: False, None: False,
    }


def test_duplicate_vehicle_ids_and_plates_fail_all_affected_rows(spark, quality_results):
    frame = vehicle_frame(
        spark,
        [
            VALID,
            (1, "SYN-002", "Synthetic", 2020, "Blue", "lsn-2"),
            (3, "SYN-003", "Synthetic", 2020, "Blue", "lsn-3"),
            (4, "SYN-003", "Synthetic", 2020, "Blue", "lsn-4"),
            (5, "SYN-005", "Synthetic", 2020, "Blue", "lsn-5"),
        ],
    )
    rows = quality_results(frame).select("LastChangeLSN", "IsValid", "PassedQualityGate").collect()
    assert all(row.IsValid for row in rows)
    assert {row.LastChangeLSN: row.PassedQualityGate for row in rows} == {
        "lsn-1": False, "lsn-2": False, "lsn-3": False, "lsn-4": False, "lsn-5": True,
    }


def test_missing_required_column_fails(spark, run_notebook_cell):
    frame = vehicle_frame(spark, [VALID]).drop("LastChangeLSN")
    with pytest.raises(AnalysisException, match="LastChangeLSN"):
        run_input_cell(run_notebook_cell, frame)


def test_empty_snapshot_fails(spark, run_notebook_cell):
    with pytest.raises(ValueError, match="Empty Bronze snapshot"):
        run_input_cell(run_notebook_cell, vehicle_frame(spark, []))
