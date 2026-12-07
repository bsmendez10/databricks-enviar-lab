# Terraform infrastructure for the ENVIAR lab

This root defines one logical environment per state. It accepts `dev`, `test`, or `prod`, and supplies a reviewed-input template only for DEV. It references the existing storage account through ARM inventory and uses the existing Databricks workspace and its assigned metastore. Changes to existing workspace, catalog, metastore, storage account, connector, or production job are outside Terraform ownership here.

## DEV proposal

| Resource | Proposed configuration |
| --- | --- |
| ADLS | Two private containers, `enviar-dev-bronze` and `enviar-dev-managed`, in `stenviardatalab26`. The managed catalog root uses the `unity-catalog/` prefix. The published Bronze snapshot will use `vehicles/` in the Bronze container. |
| Storage identity | A dedicated system-assigned Access Connector in East US is the default. An existing environment-scoped connector identity can be supplied after verifying its attachment, permissions, and network access. The existing lab connector backs both live storage credentials, so reusing its current identity would combine lab and DEV access. |
| Azure role assignments | Storage Blob Data Reader on DEV Bronze, Storage Blob Data Contributor on DEV managed storage, and Storage Blob Delegator at account scope for user delegation. For a verified existing identity with an equivalent Delegator assignment, set `reuse_existing_storage_delegation` to avoid creating a duplicate. Review inherited Azure roles and ADLS ACLs before relying on these boundaries. |
| Unity Catalog | Two storage credentials and two external locations, with read-only Bronze and file events disabled. One catalog, `enviar_lab_dev`, with `bronze`, `silver`, and `gold` schemas. The expected existing metastore ID is checked before configuring credentials. |
| Databricks principals | Separate deployment and runtime service principals with workspace access. Only runtime receives Unity Catalog grants. Provisioning runs as a separate authorized caller. |
| Runtime grants | `USE_CATALOG` on DEV, `USE_SCHEMA` and `SELECT` on its three schemas, and `CREATE_TABLE` where the current notebooks bootstrap objects. Silver and Gold also have `MODIFY`. The Bronze external location allows external-table registration and is read-only for storage operations. These grants cover the target's current and future objects at schema scope. Revisit them if tables are pre-created under a separate owner. |

The expected DEV create set is 21 resources with the default inputs. This is a count from the configuration. The plan and cloud permissions must be verified before approval. ADF publication, Bronze table initialization, downstream views, service-principal assignment rights, job/folder ACLs, and federation remain follow-up work. The bundle's existing Bronze path is provisional and needs a separately approved change before any deployment.

The provisioning identity needs ARM read access for planning and workspace access to inspect the assigned metastore. A future apply would require the Azure rights to create the containers and connector and assign roles, plus Databricks rights to create workspace service principals and the listed Unity Catalog objects and grants. Keep Azure role-assignment authority restricted. Grant deployment identity workspace folder/job management and the ability to assign the approved runtime principal when bundle adoption is approved. Keep these rights separate from the runtime's data grants.

## Format, validate, and plan

Use Terraform 1.17.1 and the provider versions and checksums in the lock file. The [GitHub Actions design](github-actions/README.md) describes the Ubuntu validation job and the proposed DEV-only OIDC plan. For a local read-only plan on an approved runner, use Azure CLI authentication for the intended subscription and Databricks CLI OAuth authentication for the reviewed workspace. Ensure both CLIs are on `PATH`. Check the Azure token using an expiration-only query to avoid exposing the token.

```powershell
az account get-access-token --resource https://management.azure.com/ --query expires_on -o tsv
databricks metastores current -p DEFAULT
$env:TF_VAR_subscription_id = az account show --query id -o tsv
$env:DATABRICKS_CONFIG_PROFILE = 'DEFAULT'
$env:DATABRICKS_AUTH_TYPE = 'databricks-cli'
terraform -chdir=infra/terraform init -backend=false -input=false
terraform -chdir=infra/terraform fmt -check -recursive
terraform -chdir=infra/terraform validate
terraform -chdir=infra/terraform test
terraform -chdir=infra/terraform plan -input=false '-var-file=environments/dev.tfvars.example' '-out=dev.tfplan'
terraform -chdir=infra/terraform show dev.tfplan
```

The mock test runs only a synthetic Terraform plan with mocked providers. A live plan should show the reviewed creates and no changes, replacements, or deletes involving the existing lab. The initial local backend is for the DEV planning review. Recheck the plan after selecting the real backend and approved apply identity.

On the planning workstation, formatting and initialization with the lock file in read-only mode passed. The installed Databricks provider executable matched the official Windows release ZIP, whose SHA-256 matched the lock file. Windows reported the executable as Authenticode unsigned and recorded Code Integrity events 3033 and 3077 when Terraform tried to load it. Azure ARM authentication was restored and verified separately. Use an approved runner or have the endpoint security owner review this exact binary through the organization's App Control approval process before retrying validation, the mocked test, and the live DEV plan.

## State and security

- Before any apply, select an approved Azure Blob state account with private or restricted networking and Entra authentication. Use separate state containers and blob keys per target where independent access is required. Limit data-plane access to the specific state container, use native blob lease locking, and configure versioning, soft delete, and appropriate recovery controls on the chosen backend. Finalize the backend with the platform owner in its own approval. [AzureRM backend authentication and locking](https://developer.hashicorp.com/terraform/language/backend/azurerm)
- Keep plans, state, local inputs, and provider work directories out of Git. Treat plans and state as sensitive even without explicit secrets. Share only a reviewed summary. Check in the provider lock file and reviewed configuration examples.
- Use separate provisioning and deployment identity federation when later approved. Pull-request CI stays credential-free, and production federation waits for enforceable release controls.

## Interactive Linux DEV planning

Use an approved Linux execution environment with Terraform 1.17.1, Azure CLI, and Databricks CLI. Sign in interactively to the Dappzi tenant and the reviewed Databricks workspace. Confirm the active Azure subscription and Unity Catalog metastore before initializing. Use the Azure CLI session for AzureRM and the Databricks CLI OAuth profile for Databricks. Keep GitHub OIDC disabled.

For the remote-state plan, use a fresh working directory for DEV with an AzureRM backend configured for Entra ID and Azure CLI authentication (`use_azuread_auth = true`, `use_cli = true`, `use_oidc = false`). Initialize it against the approved state account, the dedicated `tfstate-enviar-dev` container, and the `dev/terraform.tfstate` blob key. Verify the state location and expected initial state before planning. Provisioning a missing backend requires separate approval. Do not reuse the DEV working directory or state key for TEST or PROD.

Run formatting, validation, and the mocked DEV test with the pinned providers, then generate a saved plan using only `environments/dev.tfvars.example`. Keep the plan and output in the approved environment. Review the proposed resource actions, subscription, metastore, and permission scopes against the DEV proposal. Stop for explicit apply approval. TEST and PROD provisioning and bundle deployment follow their respective reviews and approvals.

## Discovery and cost review

ARM inventory listed the existing workspace, storage account, Access Connector, and ADF factory in East US. Databricks confirmed the metastore assignment and the current Bronze, Silver, and Gold external locations. Those locations already cover their existing containers, so the design uses new container roots instead of nesting external locations. The restored ARM session confirmed `Standard_LRS`, HNS enabled, public networking enabled with a default allow rule, and anonymous blob access disabled. Only the existing `bronze`, `silver`, and `gold` containers were listed. The existing connector uses a system-assigned identity. Review container-level RBAC and ACLs, private connectivity requirements, Databricks serverless connectivity to the proposed containers, and role assignment propagation before approval.

This proposal adds no compute capacity, storage account, or workspace. Its estimated incremental cost at idle is limited to storage metadata, transactions, and eventual state storage. Once data and jobs are introduced, estimate storage GiB-month and transactions by account tier and redundancy, plus ADF activity, networking, and Databricks job usage as applicable. A numerical estimate needs the verified storage SKU, expected data volumes and retention, and run frequency. Neither the Terraform plan nor the Azure price list supplies those workload inputs. [ADLS pricing](https://azure.microsoft.com/en-us/pricing/details/storage/data-lake/) · [Azure Databricks pricing](https://azure.microsoft.com/en-us/pricing/details/databricks/)
