# Deployment strategy

The bundle defines three logical targets in the existing `dbw-enviar-data-lab` workspace. The target configuration exists locally. Provisioning, access controls, and job adoption are pending approval and discovery.

The [infrastructure provisioning proposal](infrastructure-provisioning-plan.md) describes the planned storage boundaries, identities, and permissions. Its proposed storage URIs require a later bundle configuration change after approval.

## Bundle targets

| Target | Catalog | Job name | Bronze path suffix | Workspace root suffix |
| --- | --- | --- | --- | --- |
| `dev` | `enviar_lab_dev` | `job_enviar_medallion_dev` | `environments/dev/vehicles/` | `dev` |
| `test` | `enviar_lab_test` | `job_enviar_medallion_test` | `environments/test/vehicles/` | `test` |
| `prod` | `enviar_lab_prod` | `job_enviar_medallion_prod` | `environments/prod/vehicles/` | `prod` |

Bronze suffixes are relative to `abfss://bronze@stenviardatalab26.dfs.core.windows.net/`. Workspace roots are below `/Workspace/Users/<deployment-identity>/.bundle/enviar-medallion/` and separate source files, artifacts, and deployment state by target. Use a stable deployment identity for each target so deployments resolve to the same state path. Each target uses the same four notebooks. Both job triggers are paused. Pass an explicit target for CLI commands. For a manual notebook session, supply the target's `catalog_name` and `environment`, plus `bronze_path` for Bronze.

## Infrastructure and permissions

- Provision the three target catalogs with `bronze`, `silver`, and `gold` schemas. The existing `enviar_lab` catalog is outside this target layout. Assign separate, non-overlapping managed storage roots for Silver and Gold by environment, for example `managed/environments/<target>/` in each layer's container. Confirm that these roots and the Bronze prefixes are authorized by Unity Catalog and the underlying Azure storage permissions.
- Give each deployment identity workspace and job-management permissions scoped to its target, including write access to the target bundle root and the right to assign its approved run identity. Restrict access to the target root and deployment state through workspace ACLs. Distinct paths provide naming isolation and still require access controls.
- Give each job run identity workspace access to its notebooks, access to the configured serverless environment, `USE CATALOG` and `USE SCHEMA` on its target, and `SELECT` on the job's input tables. Grant `MODIFY` and `SELECT` on the Silver, quarantine, and Gold tables as required by the writes and merge checks. If notebook bootstrap remains enabled, grant `CREATE TABLE` on the relevant schemas and `CREATE EXTERNAL TABLE` on the authorized Bronze external location. Verify the required grants for quarantine overwrite with the chosen table ownership model.
- Keep ADF publishing permissions scoped to the corresponding Bronze prefix. Confirm its job invocation identity, target job ID and parameter mapping before integration. Require a complete snapshot before invocation and verify the external Bronze table points to the same location as the target's task and paused file-arrival trigger. A pre-existing external table retains its registered location.
- Review effective Azure RBAC and ADLS ACLs, Unity Catalog grants, workspace ACLs, and any inherited access across all three targets. The job does not reference `scope-enviar-lab`. If a later workload needs it, review Key Vault and scope access for the relevant identity before use.

Validate configuration with `databricks bundle validate -t <target> -p DEFAULT`. Validation checks bundle resolution. Provisioning, real data access, and job behavior require separate verification.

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

## Branching strategy

| Branch | Use |
| --- | --- |
| `main` | Stable release baseline. Merge reviewed changes through pull requests after validation. |
| `develop` | Integration branch created from `main`. Open a pull request from `develop` to `main` when a release is ready. |
| `feature/*` | Short-lived branches created from `develop`. Open a pull request back to `develop`. |
| `hotfix/*` | Urgent fixes created from `main`. Open a pull request to `main`, then merge the fix back into `develop`. |

Review bundle YAML, notebook source, and documentation together. Check that notebook outputs are empty before staging. Branch merges and pull requests do not themselves authorize a deployment or job run.

## Pending discovery

- Actual catalog and prefix provisioning, managed storage roots, target workspace ACLs, and deployment and run identity assignments.
- ADF publication and invocation contract, external location grant boundaries, and ownership of the downstream views and Metric View in each target.
- Resource ownership across Terraform, bundles, and existing Azure Data Factory configuration, including how to adopt resources already in use.
- Terraform state storage and access, deployment identities, GitHub Actions authentication, and network reachability.
- Test data, acceptance criteria, approvers, promotion gates, and recovery procedures.
