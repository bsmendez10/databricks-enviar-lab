# Azure Databricks Data Architecture and Engineering

This laboratory implements an enterprise data architecture for vehicle and fleet management at ENVIAR Logística, a Colombian freight transportation company. VIANTO is a possible rebrand and remains pending discovery. The lab turns vehicle data into governed datasets for logistics analytics and reporting.

## Existing implementation

This section summarizes the supplied lab baseline. Verification of live configuration, including trigger state, is pending discovery.

The lab uses Azure Databricks Premium in workspace `dbw-enviar-data-lab`, with Azure Data Lake Storage Gen2 and Unity Catalog. The `enviar_lab` catalog contains the `bronze`, `silver`, `gold`, `performance`, and `mart_logistics` schemas. The Lakeflow Job `job_enviar_medallion` orchestrates the Bronze, Silver, and Gold notebooks. Azure Data Factory integrates using Managed Identity. Scheduled and file arrival triggers are paused.

## Medallion Architecture

| Layer | Purpose |
| --- | --- |
| Bronze | Store raw vehicle data as Parquet in `bronze.vehicles_raw`. |
| Silver | Publish validated and standardized vehicle data in the Delta table `silver.vehicles`. Rejected records are held in `silver.vehicles_quarantine`. |
| Gold | Track vehicle history in the SCD Type 2 dimension `gold.dim_vehicle` and expose current records and a brand-level materialized view. |

Data flows from Bronze to Silver to Gold. The `mart_logistics` schema exposes a logical fleet summary and a semantic layer through a Metric View.

## DevOps objective

Establish a Dev, Test, and Prod delivery workflow using Git, VS Code, Codex, Databricks CLI, Declarative Automation Bundles, Terraform, automated testing, and GitHub Actions. The local bundle defines three logical targets in the same workspace. Infrastructure provisioning, identity assignments, and promotion controls remain pending.

## Documentation

- [Business context](docs/business-context.md)
- [Current architecture](docs/current-architecture.md)
- [Existing assets](docs/existing-assets.md)
- [Deployment strategy](docs/deployment-strategy.md)
- [Testing strategy](docs/testing-strategy.md)
- [Engineering guidelines](AGENTS.md)
