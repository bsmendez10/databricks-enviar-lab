provider "azurerm" {
  features {}
  subscription_id                 = var.subscription_id
  resource_provider_registrations = "none"
}

provider "databricks" {
  host = var.workspace_host
}

data "azurerm_resource_group" "lab" {
  name = var.resource_group_name
}

# ARM inventory lookup avoids fetching storage account keys.
data "azurerm_resources" "storage" {
  name                = var.storage_account_name
  resource_group_name = data.azurerm_resource_group.lab.name
  type                = "Microsoft.Storage/storageAccounts"
}

data "databricks_current_metastore" "workspace" {}

locals {
  prefix             = "enviar-${var.environment}"
  storage_account_id = one(data.azurerm_resources.storage.resources).id
  storage_roles = {
    bronze  = "Storage Blob Data Reader"
    managed = "Storage Blob Data Contributor"
  }
  runtime_schema_privileges = {
    bronze = ["USE_SCHEMA", "SELECT", "CREATE_TABLE"]
    silver = ["USE_SCHEMA", "SELECT", "MODIFY", "CREATE_TABLE"]
    gold   = ["USE_SCHEMA", "SELECT", "MODIFY", "CREATE_TABLE"]
  }
  storage_identity = var.existing_storage_identity == null ? {
    access_connector_id = azurerm_databricks_access_connector.target[0].id
    principal_id        = azurerm_databricks_access_connector.target[0].identity[0].principal_id
    managed_identity_id = null
  } : var.existing_storage_identity
}

resource "azurerm_storage_container" "target" {
  for_each = local.storage_roles

  name                  = "${local.prefix}-${each.key}"
  storage_account_id    = local.storage_account_id
  container_access_type = "private"

  lifecycle {
    prevent_destroy = true
  }
}

resource "azurerm_databricks_access_connector" "target" {
  count = var.existing_storage_identity == null ? 1 : 0

  name                = "ac-${local.prefix}-uc"
  resource_group_name = data.azurerm_resource_group.lab.name
  location            = var.storage_region

  identity {
    type = "SystemAssigned"
  }
}

resource "azurerm_role_assignment" "storage_delegation" {
  count = var.existing_storage_identity != null && var.reuse_existing_storage_delegation ? 0 : 1

  scope                = local.storage_account_id
  role_definition_name = "Storage Blob Delegator"
  principal_id         = local.storage_identity.principal_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_role_assignment" "container_access" {
  for_each = local.storage_roles

  scope                = azurerm_storage_container.target[each.key].resource_manager_id
  role_definition_name = each.value
  principal_id         = local.storage_identity.principal_id
  principal_type       = "ServicePrincipal"
}

resource "databricks_service_principal" "workload" {
  for_each = toset(["deployment", "runtime"])

  display_name     = "sp-${local.prefix}-${each.key}"
  workspace_access = true
}

resource "databricks_storage_credential" "target" {
  for_each = local.storage_roles

  name      = "cred_enviar_${var.environment}_${each.key}"
  read_only = each.key == "bronze"

  azure_managed_identity {
    access_connector_id = local.storage_identity.access_connector_id
    managed_identity_id = local.storage_identity.managed_identity_id
  }

  depends_on = [
    azurerm_role_assignment.storage_delegation,
    azurerm_role_assignment.container_access,
  ]

  lifecycle {
    precondition {
      condition     = data.databricks_current_metastore.workspace.id == var.metastore_id
      error_message = "The workspace must use the reviewed Unity Catalog metastore."
    }
    precondition {
      condition     = !var.reuse_existing_storage_delegation || var.existing_storage_identity != null
      error_message = "Existing Storage Blob Delegator access can be reused only with an existing identity."
    }
  }
}

resource "databricks_external_location" "target" {
  for_each = local.storage_roles

  name               = "enviar_${var.environment}_${each.key}"
  url                = "abfss://${azurerm_storage_container.target[each.key].name}@${var.storage_account_name}.dfs.core.windows.net/"
  credential_name    = databricks_storage_credential.target[each.key].name
  read_only          = each.key == "bronze"
  enable_file_events = false
}

resource "databricks_catalog" "target" {
  name         = "enviar_lab_${var.environment}"
  storage_root = "${databricks_external_location.target["managed"].url}unity-catalog/"

  lifecycle {
    prevent_destroy = true
  }
}

resource "databricks_schema" "layer" {
  for_each = local.runtime_schema_privileges

  catalog_name = databricks_catalog.target.name
  name         = each.key

  lifecycle {
    prevent_destroy = true
  }
}

resource "databricks_grant" "runtime_catalog" {
  catalog    = databricks_catalog.target.name
  principal  = databricks_service_principal.workload["runtime"].application_id
  privileges = ["USE_CATALOG"]
}

resource "databricks_grant" "runtime_schema" {
  for_each = local.runtime_schema_privileges

  schema     = databricks_schema.layer[each.key].id
  principal  = databricks_service_principal.workload["runtime"].application_id
  privileges = each.value
}

resource "databricks_grant" "runtime_bronze_registration" {
  external_location = databricks_external_location.target["bronze"].name
  principal         = databricks_service_principal.workload["runtime"].application_id
  privileges        = ["CREATE_EXTERNAL_TABLE"]
}
