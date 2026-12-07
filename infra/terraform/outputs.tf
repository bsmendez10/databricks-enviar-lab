output "catalog_name" {
  value = databricks_catalog.target.name
}

output "bronze_vehicles_path" {
  value = "${databricks_external_location.target["bronze"].url}vehicles/"
}

output "deployment_application_id" {
  value = databricks_service_principal.workload["deployment"].application_id
}

output "runtime_application_id" {
  value = databricks_service_principal.workload["runtime"].application_id
}
