# Current architecture

This baseline reflects the existing implementation described for the lab. Live configuration remains pending discovery.

| Component | Existing implementation |
| --- | --- |
| Cloud provider | Microsoft Azure |
| Data platform | Azure Databricks Premium |
| Workspace | `dbw-enviar-data-lab` |
| Storage | Azure Data Lake Storage Gen2 |
| Governance | Unity Catalog |
| Catalog | `enviar_lab` |
| Schemas | `bronze`, `silver`, `gold`, `performance`, `mart_logistics` |
| Authentication | Microsoft Entra ID, Managed Identities, and Service Principals |

## Orchestration

- The existing Lakeflow Job `job_enviar_medallion` uses notebooks for Bronze, Silver, and Gold.
- The job uses parameters, task values, conditional execution, retries, timeouts, and repair runs.
- Azure Data Factory integrates using Managed Identity.
- Scheduled and file arrival triggers are paused.

## Pending discovery

- Azure subscription, resource groups, storage account and paths, and network configuration.
- Identity assignments, Unity Catalog grants, and storage access configuration.
- Notebook paths, job task dependencies, parameter values, retry and timeout settings, and compute configuration.
- How the existing workspace, job, and notebooks map to the proposed Dev, Test, and Prod environments.
- Azure Data Factory pipeline details, trigger definitions, and scope of the paused triggers.

See [existing assets](existing-assets.md) for the data objects served by this architecture.
