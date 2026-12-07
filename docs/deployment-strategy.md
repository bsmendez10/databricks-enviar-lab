# Deployment strategy

The objective is to introduce enterprise DevOps practices for the existing fleet lab. Dev, Test, and Prod are target environments. Their provisioning and mapping to Azure and Databricks resources are pending discovery.

## Proposed environment roles

| Environment | Intended use |
| --- | --- |
| Dev | Develop and review changes using Git, VS Code, and Codex. Run local tests and configuration checks. |
| Test | Verify approved changes against representative data. Check pipeline behavior, data quality, and orchestration before promotion. |
| Prod | Apply approved releases to production workloads and verify the release against the agreed checks. |

## Proposed delivery workflow

- Track versioned changes in Git and review them before promotion. Use GitHub Actions to automate tests and configuration validation.
- Define eligible Databricks workloads and environment targets through Declarative Automation Bundles. Use Databricks CLI for bundle validation and explicitly approved deployment operations.
- Use Terraform for infrastructure and governance resources assigned to it after discovery. Establish ownership for each resource before adopting existing resources into automation.
- Promote the same reviewed revision across environments with environment-specific configuration and scoped identities.
- Require explicit approval before infrastructure changes, bundle deployments, job execution, or trigger activation. Preserve the current paused trigger state until activation is approved.

## Pending discovery

- Environment boundaries and the role of `dbw-enviar-data-lab` in the target topology.
- Resource ownership across Terraform, bundles, and existing Azure Data Factory configuration, including how to adopt resources already in use.
- Terraform state storage and access, deployment identities, GitHub Actions authentication, and network reachability.
- Test data, acceptance criteria, approvers, promotion gates, and recovery procedures.
