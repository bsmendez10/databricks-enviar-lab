variable "environment" {
  type        = string
  description = "Logical environment. Use separate state for each environment."

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "Choose dev, test, or prod."
  }
}

variable "subscription_id" {
  type        = string
  description = "Azure subscription ID supplied by the provisioning session."
}

variable "resource_group_name" {
  type        = string
  description = "Existing resource group containing the storage account."
}

variable "storage_account_name" {
  type        = string
  description = "Existing hierarchical namespace-enabled storage account."
}

variable "storage_region" {
  type        = string
  description = "Azure region of the existing storage account."
}

variable "workspace_host" {
  type        = string
  description = "Existing Azure Databricks workspace HTTPS URL."
}

variable "metastore_id" {
  type        = string
  description = "Expected ID of the metastore attached to the existing workspace."
}

variable "existing_storage_identity" {
  type = object({
    access_connector_id = string
    principal_id        = string
    managed_identity_id = optional(string)
  })
  default     = null
  description = "Optional verified, environment-scoped identity already attached to an Access Connector. Omit to propose a dedicated system-assigned connector."
}

variable "reuse_existing_storage_delegation" {
  type        = bool
  default     = false
  description = "Skip the account-scoped Storage Blob Delegator assignment when it is already verified for the supplied existing identity."
}
