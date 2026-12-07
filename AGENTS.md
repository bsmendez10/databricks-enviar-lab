# Engineering guidelines

This repository supports the ENVIAR Logística vehicle and fleet management lab. Use the [current architecture](docs/current-architecture.md) and [asset inventory](docs/existing-assets.md) as the baseline for changes. Record unknown implementation details as pending discovery and keep proposed Dev, Test, and Prod changes in the [deployment strategy](docs/deployment-strategy.md).

- Apply least privilege to Azure and Databricks identities. Scope permissions to the resources and actions each workload needs. Prefer managed identities where supported.
- Never hardcode credentials in code, notebooks, configuration, tests, or documentation. Retrieve secrets at runtime through an approved secret store and keep them out of logs.
- Minimize Databricks compute costs. Size compute to the workload, configure auto-termination for interactive compute where supported, and use incremental processing when practical. Review runtime and cost before increasing capacity.
- Obtain explicit approval before deploying resources or executing Databricks jobs, including reruns and backfills.
- Keep ingestion, transformation, and publishing modular. Separate environment-specific settings from pipeline logic and document dataset contracts and quality rules.
- Design pipelines to be idempotent. Use stable keys and explicit write semantics so retries and reprocessing produce consistent results without duplicating records. Preserve the ability to recover from partial failures.
- Use Git to review pipeline, infrastructure, and configuration changes together. Keep environment-specific configuration explicit and reviewable across Dev, Test, and Prod.
- Prefer automated local tests for transformation logic, data quality rules, and retry behavior. Cover changes to the vehicle dimension with tests for SCD Type 2 history and current-record behavior.
- Keep scheduled and file arrival triggers paused unless the user explicitly approves enabling them. Confirm the target environment and scope before any approved deployment or job run.
