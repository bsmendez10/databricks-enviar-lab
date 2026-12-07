mock_provider "azurerm" {
  mock_data "azurerm_resources" {
    defaults = {
      resources = [{
        id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg-synthetic/providers/Microsoft.Storage/storageAccounts/synthetictest"
      }]
    }
  }
}

mock_provider "databricks" {
  mock_data "databricks_current_metastore" {
    defaults = {
      id = "00000000-0000-0000-0000-000000000002"
    }
  }
}

run "dev_topology" {
  command = plan

  variables {
    environment          = "dev"
    subscription_id      = "00000000-0000-0000-0000-000000000001"
    resource_group_name  = "rg-synthetic"
    storage_account_name = "synthetictest"
    storage_region       = "eastus"
    workspace_host       = "https://adb-0000000000000000.2.azuredatabricks.net"
    metastore_id         = "00000000-0000-0000-0000-000000000002"
  }

  assert {
    condition     = azurerm_storage_container.target["bronze"].name == "enviar-dev-bronze" && azurerm_storage_container.target["managed"].name == "enviar-dev-managed"
    error_message = "DEV must use distinct Bronze and managed containers."
  }

  assert {
    condition     = databricks_catalog.target.name == "enviar_lab_dev" && toset(keys(databricks_schema.layer)) == toset(["bronze", "silver", "gold"])
    error_message = "DEV must use its own catalog and all three medallion schemas."
  }

  assert {
    condition     = databricks_external_location.target["bronze"].read_only && !databricks_external_location.target["managed"].read_only && alltrue([for location in databricks_external_location.target : !location.enable_file_events])
    error_message = "Bronze must be read-only, managed storage writable, and file events disabled."
  }

  assert {
    condition     = azurerm_role_assignment.container_access["bronze"].role_definition_name == "Storage Blob Data Reader" && azurerm_role_assignment.container_access["managed"].role_definition_name == "Storage Blob Data Contributor"
    error_message = "Storage privileges must match the layer's read/write requirements."
  }

  assert {
    condition     = databricks_service_principal.workload["deployment"].display_name != databricks_service_principal.workload["runtime"].display_name
    error_message = "Deployment and runtime must use separate service principals."
  }
}
