# Existing assets

The following objects belong to the `enviar_lab` Unity Catalog catalog. Names are shown as `schema.object`.

| Object | Existing role |
| --- | --- |
| `bronze.vehicles_raw` | Raw vehicle data in Parquet. |
| `silver.vehicles` | Validated and standardized vehicle data in a Delta table. |
| `silver.vehicles_quarantine` | Rejected vehicle records. |
| `gold.dim_vehicle` | Vehicle dimension implementing Slowly Changing Dimension (SCD) Type 2 to retain attribute history. |
| `gold.vw_current_vehicles` | View exposing current vehicle records. |
| `gold.mv_vehicles_by_brand` | Materialized view for vehicles by brand. |
| `mart_logistics.vw_fleet_summary` | View implementing the logical fleet data mart. |
| `mart_logistics.metrics_fleet` | Metric View implementing the fleet semantic layer. |

## Pending discovery

- Table and view definitions, column types, keys, and upstream dependencies.
- Silver validation rules and quarantine handling.
- SCD Type 2 change detection rules, effective dates, and current-record logic.
- Materialized view refresh behavior and Metric View measures and dimensions.
- Objects and intended use of the `performance` schema.
