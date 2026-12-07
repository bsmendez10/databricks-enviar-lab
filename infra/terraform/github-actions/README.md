# Terraform GitHub Actions design

## Credential-free validation

`Terraform validation` runs on GitHub-hosted Ubuntu 24.04 for pull requests into `develop` or `main`, or by manual dispatch. It pins Terraform 1.17.1 and uses the provider lock file in read-only mode with AzureRM 4.56.0 and Databricks 1.145.0. It checks formatting, initializes without a backend, validates both provider schemas, and runs the existing mocked DEV plan test. The job grants repository contents read access and has no OIDC token permission or cloud authentication. Provider downloads require outbound network access.

## Activation prerequisites for authenticated DEV planning

The [DEV plan workflow](../../../.github/workflows/terraform-dev-plan.yml) is pinned to the action revisions recorded in the successful [Terraform validation run](https://github.com/bsmendez10/databricks-enviar-lab/actions/runs/47903986770). The file must be present on the default branch for manual dispatch. The planning job accepts dispatch only from protected `develop`, uses the `dev` environment, requires `ENABLE_TERRAFORM_DEV_PLAN=true`, and has no target or path override input. A change to the workflow on `develop` runs only a credential-free approval check. That job has no OIDC permissions. DEV and TEST require manual approval and allow self-approval. PROD requires independent approval. Keep administrator bypass disabled and verify the DEV review gate before enabling federation.

| Identity | Authentication and minimum access |
| --- | --- |
| Azure DEV planning identity | Pre-existing Dappzi-tenant Entra application/service principal or approved user-assigned managed identity. Give it ARM Reader access scoped to the existing lab resource group for inventory. Give it Storage Blob Data Contributor on the dedicated DEV state container for backend read and lease operations. It receives no ARM provisioning, role-assignment, or workload-data access. |
| Databricks DEV planning identity | Pre-existing Databricks service principal assigned to the reviewed workspace. Grant workspace access and permission to read the current metastore assignment. Add only the resource metadata reads needed to refresh objects when DEV state starts tracking resources. No Unity Catalog writes, workspace administration, compute, or job execution privileges. |
| Provisioning, deployment, runtime, storage | Retain separate owners and identities for an explicitly approved future apply, bundle deployment, job runs, and storage access. None is assumed by the plan job. The two plan identities and the state backend must exist before the workflow can run, so their bootstrap belongs to a separate approval. |

Both policies use issuer `https://token.actions.githubusercontent.com` and an exact `sub` for the approved repository and `dev` environment. Check whether this repository uses immutable IDs or a customized subject before registering it. Azure uses audience `api://AzureADTokenExchange` with the AzureRM provider and backend's native OIDC support. Databricks uses its account ID as the audience for `github-oidc`, plus the DEV plan principal's application ID and workspace host from the reviewed DEV input. Keep the two trust policies separate and use no wildcard subjects, PATs, or client secrets. Verify claims without printing a JWT. [Azure OIDC prerequisites](https://learn.microsoft.com/en-us/azure/developer/github/connect-from-azure-openid-connect) · [Databricks GitHub federation](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/provider-github)

Use a repository variable for the enable flag. Store the operational identifiers as GitHub environment secrets scoped to `dev` so they are masked in the public Actions logs. These settings contain identifiers used for OIDC configuration. They contain no client secret or token.

| GitHub configuration | Purpose |
| --- | --- |
| `ENABLE_TERRAFORM_DEV_PLAN` | Explicit enable flag. Leave unset until activation is approved. |
| `AZURE_DEV_PLAN_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | Azure planning identity, tenant, and subscription. |
| `DATABRICKS_DEV_PLAN_CLIENT_ID` | Application ID of the Databricks planning identity. |
| `TF_DEV_STATE_ACCOUNT` | Approved state account with access restricted to the approved runner path. |

## Remote state and plan handling

The [backend template](dev-backend.tf.example) uses native Entra OIDC and fixes the container to `tfstate-enviar-dev` and the blob key to `dev/terraform.tfstate`. Before activation, approve and bootstrap the state container separately, verify secure transport, encryption, versioning, soft delete, and recovery, and document the expected initial state. Never fall back to local state in the authenticated workflow. Use native blob lease locking with a bounded timeout and serialize DEV runs. Keep TEST and PROD state in separately authorized containers with their own keys and identities.

For this lab, the private DEV container uses the existing public storage endpoint. The DEV planner uses the container-scoped Entra role and the backend's `use_azuread_auth = true` and `use_oidc = true` settings. Do not supply `ARM_ACCESS_KEY` or `ARM_SAS_TOKEN`. The lab accepts that Shared Key remains enabled at the account level, so authorized account-key holders can still access the container outside Terraform's Entra path. Anonymous access stays disabled.

Sign in with a Databricks account administrator before managing the DEV service principal's federation policy. Use the Databricks account ID from the existing local profile, rather than the workspace, metastore, or Azure tenant ID.

```powershell
databricks auth login --host https://accounts.azuredatabricks.net --account-id $DatabricksAccountId --profile ENVIAR-ACCOUNT --skip-workspace
```

Verify that an approved GitHub-hosted runner can reach the Azure Blob endpoint, ARM, and the Databricks workspace within existing network policies. OIDC authenticates the job and does not provide network connectivity. If required private endpoints are unreachable, leave the job disabled until a supported runner networking setup is approved. [AzureRM backend authentication and locking](https://developer.hashicorp.com/terraform/language/backend/azurerm)

The workflow fixes its input to `environments/dev.tfvars.example`. Terraform diagnostics and the binary plan are kept in a private ephemeral directory and removed at exit. It publishes only resource-action counts, rejects managed updates, replacements, or deletes in the initial DEV plan, and has no apply or artifact upload step. Diagnose failures in an approved restricted session with equivalent read permissions rather than printing Terraform trace logs or uploading raw state or plan JSON.

## Readiness and promotion

Ubuntu validation passed on rollout commit `57f9477` and on PR head `3bf81a8`, with one mocked DEV test passing in each run. The Terraform configuration, provider lock, and tests match across those commits. The successful validation did not exercise authentication, the remote backend, or live provider reads.

Azure CLI ARM access and Databricks CLI access were verified on the planning workstation. The proposed DEV planning principals were not found in read-only lookups. No approved state account or DEV state container has been selected. Keep the enable flag unset until the plan identity, federation, state, and network checks pass.

| Target | State container and blob key | Planning and federation |
| --- | --- | --- |
| DEV | `tfstate-enviar-dev` / `dev/terraform.tfstate` | Approve or supply the two DEV plan identities, a restricted state account, exact OIDC policies, and runner controls. Verify access and collect a live plan before requesting apply approval. |
| TEST | `tfstate-enviar-test` / `test/terraform.tfstate` | Reserve separate state and identity scopes. Prepare reviewed TEST inputs after DEV verification. |
| PROD | `tfstate-enviar-prod` / `prod/terraform.tfstate` | Keep federation disabled until production release and approval controls are enforced. Review PROD inputs and permissions separately. |

Before any apply, compare the live DEV plan to the reviewed create set. Reject changes to existing lab resources and verify the storage, principal, and role scopes. If the GitHub controls cannot be approved, an existing organization-approved Terraform runner with a read-capable Azure and Databricks session can produce the plan under the same review requirements.
